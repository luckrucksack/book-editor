"""Run the book's own Perl, and believe only what it prints.

The strongest check available on a code claim is to run the code. The book's
examples are runnable, so they are run: with the system perl, against the CPAN
modules the book names, in a scratch directory that is emptied afterwards.

The modules are installed into a lib of their own rather than into the system
perl, so a checkout of this repo does not modify the machine's Perl. The
directory is resolved here, and `bverify setup-perl` is what fills it.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from .model import Claim, Evidence, Outcome, Verdict, VerifierError

REPO = Path(__file__).resolve().parent.parent
PROFILE_LIB = Path.home() / ".hermes/profiles/book-editor/perl5"
DEFAULT_TIMEOUT = 60

# The CPAN distributions the book's own `use` statements name, in the order the
# book first mentions them. Installed with --notest: the tests of a distribution
# are not what this package checks, the book's code is.
BOOK_MODULES = (
    "Music::Scales",
    "Music::Note::Frequency",
    "MIDI::Util",
    "MIDI::Drummer::Tiny",
    "MIDI::Drummer::Tiny::Grooves",
    "Algorithm::Combinatorics",
    "Data::Dumper::Compact",
    "MIDI",
)

CPANM_URL = "https://cpanmin.us"


def _cpanm() -> Path:
    for candidate in (REPO / "bin/cpanm", PROFILE_LIB.parent / "bin/cpanm"):
        if candidate.exists():
            return candidate
    raise VerifierError(
        f"no cpanm on this machine. Fetch it with: "
        f"curl -L {CPANM_URL} -o {REPO / 'bin/cpanm'} && chmod +x {REPO / 'bin/cpanm'}"
    )


def _loads(module: str, lib: Path) -> bool:
    proc = subprocess.run(
        ["perl", "-M" + module, "-e", "1"],
        env=perl_env(lib / "lib/perl5"),
        capture_output=True,
        text=True,
        timeout=60,
    )
    return proc.returncode == 0


def setup(force: bool = False) -> int:
    """Install the book's CPAN modules into the profile-local lib.

    Idempotent, so it doubles as a check: a module that already loads is left
    alone. `force` reinstalls the lot, which is what a reader wants after
    changing the perl this runs under.
    """
    lib = PROFILE_LIB
    missing = [name for name in BOOK_MODULES if force or not _loads(name, lib)]
    if not missing:
        print(f"all {len(BOOK_MODULES)} modules load from {lib}")
        return 0
    cpanm = _cpanm()
    print(f"installing {len(missing)} into {lib}: {', '.join(missing)}")
    lib.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [str(cpanm), f"--local-lib={lib}", "--notest", *missing], text=True, timeout=1800
    )
    if proc.returncode != 0:
        raise VerifierError(f"cpanm exited {proc.returncode}")
    still_missing = [name for name in BOOK_MODULES if not _loads(name, lib)]
    if still_missing:
        raise VerifierError(f"these still do not load: {', '.join(still_missing)}")
    print(f"all {len(BOOK_MODULES)} modules load from {lib}")
    return 0


def perl_lib() -> Path | None:
    """The local CPAN lib, or None to use the system perl's own @INC."""
    override = os.environ.get("BVERIFY_PERL5LIB")
    if override:
        path = Path(override).expanduser()
        if not path.exists():
            raise VerifierError(f"BVERIFY_PERL5LIB points at {path}, which does not exist")
        return path
    for candidate in (PROFILE_LIB / "lib/perl5", REPO / "perl5/lib/perl5"):
        if candidate.exists():
            return candidate
    return None


def perl_env(lib: Path | None = None) -> dict[str, str]:
    env = dict(os.environ)
    lib = lib if lib is not None else perl_lib()
    if lib is not None:
        existing = env.get("PERL5LIB")
        env["PERL5LIB"] = f"{lib}{os.pathsep}{existing}" if existing else str(lib)
    return env


def system_perl_version(interpreter: str = "perl") -> str:
    proc = subprocess.run(
        [interpreter, "-V:version"], capture_output=True, text=True, timeout=30
    )
    match = re.search(r"version='([\d.]+)'", proc.stdout)
    if not match:
        raise VerifierError(f"could not read the perl version from {interpreter}: {proc.stdout!r}")
    return match.group(1)


# Interpreters besides the default one. A snippet that will not run has two
# possible causes — the book is wrong, or this machine's perl is older than the
# book requires — and telling those apart needs a second interpreter at or above
# the version the book names. Homebrew's is the one this machine can have, and
# `brew install perl` is what puts it there.
ALTERNATIVE_PERLS = ("/opt/homebrew/bin/perl", "/usr/local/bin/perl")


def other_perls() -> list[str]:
    """Every perl besides the default that this machine actually has."""
    return [path for path in ALTERNATIVE_PERLS if Path(path).exists()]


@dataclass(frozen=True, slots=True)
class PerlRun:
    """What running a snippet produced, and where it left its files."""

    returncode: int
    stdout: str
    stderr: str
    workdir: Path

    def files(self, suffix: str = ".mid") -> list[Path]:
        return sorted(self.workdir.glob(f"*{suffix}"))


def run(
    code: str,
    *,
    timeout: int = DEFAULT_TIMEOUT,
    keep: bool = False,
    interpreter: str | None = None,
) -> PerlRun:
    """Run a Perl snippet in a scratch directory with the book's modules on @INC.

    The directory is removed before returning unless `keep` is set, because a
    caller that needs the files (a MIDI parse) reads them in a `with` block of
    its own. Residue is the producer's to clean, not a sweeper's.

    `interpreter` names the perl to use; the default is whatever `perl` resolves
    to, which is the one the book's code runs on here.
    """
    workdir = Path(tempfile.mkdtemp(prefix="bverify-perl-"))
    script = workdir / "snippet.pl"
    script.write_text(code, encoding="utf-8")
    try:
        proc = subprocess.run(
            [interpreter or "perl", str(script)],
            cwd=workdir,
            env=perl_env(),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        shutil.rmtree(workdir, ignore_errors=True)
        raise VerifierError(f"the book's code did not finish within {timeout}s") from exc
    run_result = PerlRun(
        returncode=proc.returncode,
        stdout=proc.stdout,
        stderr=proc.stderr,
        workdir=workdir,
    )
    if not keep:
        shutil.rmtree(workdir, ignore_errors=True)
    return run_result


def normalize(text: str) -> list[str]:
    """Output compared as lines: trailing spaces and trailing blank lines dropped."""
    lines = [line.rstrip() for line in text.splitlines()]
    while lines and not lines[-1]:
        lines.pop()
    return lines


def _method(interpreter: str | None = None, versions: str | None = None) -> str:
    version = versions if versions is not None else system_perl_version(interpreter or "perl")
    lib = perl_lib()
    where = f", modules from {lib}" if lib else ", system @INC only"
    return f"perl {version}{where}"


def verify_perl_stdout(claim: Claim) -> Outcome:
    """What the book's code prints, against what the book says it prints.

    `params["extract"]` narrows the comparison to one captured group, for a claim
    about a single value inside a longer transcript. Without it the whole stdout
    is compared line by line.
    """
    run_result = run(claim.params["code"])
    transcript = normalize(run_result.stdout)
    expected = claim.expected if isinstance(claim.expected, list) else [claim.expected]
    expected = [line.rstrip() for line in expected]
    extract = claim.params.get("extract")
    if extract:
        match = re.search(extract, "\n".join(transcript), re.M)
        got = match.group(1) if match else None
    else:
        got = transcript
    evidence = Evidence(
        method=_method(),
        detail=(
            f"ran {len(claim.params['code'].splitlines())} lines; "
            f"exit {run_result.returncode}; stdout -> {transcript}"
            + (f"; stderr -> {normalize(run_result.stderr)}" if run_result.stderr.strip() else "")
            + (f"; compared the group matched by {extract!r} -> {got!r}" if extract else "")
        ),
        result=got,
    )
    if run_result.returncode != 0:
        return (
            Verdict.UNVERIFIABLE,
            f"the book's code exited {run_result.returncode}: "
            f"{(normalize(run_result.stderr) or ['no message'])[-1]}",
            evidence,
        )
    if extract and got is None:
        return (
            Verdict.UNVERIFIABLE,
            f"the code ran but its output did not match {extract!r}, so there was nothing to compare",
            evidence,
        )
    if got == (expected[0] if extract and len(expected) == 1 else expected):
        return Verdict.VERIFIED, f"{claim.assertion} — holds", evidence
    return (
        Verdict.CONTRADICTED,
        f"{claim.assertion} — the book says {expected!r}, the code prints {got!r}",
        evidence,
    )


def verify_perl_runs(claim: Claim) -> Outcome:
    """Whether the book's example runs, on every perl this machine can offer.

    A printed example is offered as something the reader can type and run, so "it
    runs" is a claim the page makes whether or not it says so. But a snippet that
    fails to run has two possible causes, and they are different findings: the
    book is wrong, or this machine's perl is older than the version the book
    requires. Only one of them is a defect in the book.

    So the snippet is run on the default perl and on every other interpreter this
    machine has. It is contradicted only when it fails on all of them, which is
    the book's problem on any version. When it fails on the old perl and passes on
    a newer one, the honest answer is that this machine cannot tell, and that is
    reported as unverifiable rather than as an error in the book: a false alarm
    costs more than a missing finding, because a wrong error sends the author
    looking in the wrong place.
    """
    code = claim.params["code"]
    interpreters: list[str | None] = [None, *other_perls()]

    outcomes: list[tuple[str, str, PerlRun]] = []
    for interpreter in interpreters:
        result = run(code, interpreter=interpreter)
        label = interpreter or "the default perl"
        outcomes.append((label, system_perl_version(interpreter or "perl"), result))

    versions = ", ".join(version for _, version, _ in outcomes)
    detail = "; ".join(
        f"{label} (perl {version}) exit {result.returncode}"
        + (
            f": {(normalize(result.stderr) or ['no message'])[-1]}"
            if result.returncode
            else ""
        )
        for label, version, result in outcomes
    )
    evidence = Evidence(
        method=_method(versions=versions),
        detail=f"ran {len(code.splitlines())} lines on {len(outcomes)} interpreter(s); {detail}",
        result=[result.returncode for _, _, result in outcomes],
    )

    failed = [(label, version, result) for label, version, result in outcomes if result.returncode]
    passed = [(label, version, result) for label, version, result in outcomes if not result.returncode]

    if not failed:
        return Verdict.VERIFIED, f"{claim.assertion} — holds", evidence
    if passed:
        return (
            Verdict.UNVERIFIABLE,
            f"{claim.assertion} — the example runs on perl {passed[0][1]} and fails on perl "
            f"{failed[0][1]}, so this is a version difference rather than something the book "
            f"got wrong, and this machine cannot settle which version the page assumes",
            evidence,
        )
    label, version, result = failed[0]
    return (
        Verdict.CONTRADICTED,
        f"{claim.assertion} — the example exited {result.returncode} on every perl this "
        f"machine has ({versions}): {(normalize(result.stderr) or ['no message'])[-1]}",
        evidence,
    )


def verify_perl_constant(claim: Claim) -> Outcome:
    """A constant read from the library the book uses, by asking the library.

    Used for a claim like "MIDI files use 96 PPQ": the check is what the module
    the book calls actually defines, printed by that module, not a number typed
    into this file.
    """
    code = claim.params["code"]
    run_result = run(code)
    got = run_result.stdout.strip()
    evidence = Evidence(
        method=_method(),
        detail=f"ran `{code.strip()}` -> {got!r}" + (f"; stderr {run_result.stderr.strip()[-200:]!r}" if run_result.stderr.strip() else ""),
        result=got,
    )
    if run_result.returncode != 0:
        return Verdict.UNVERIFIABLE, f"the probe exited {run_result.returncode}", evidence
    if got == str(claim.expected):
        return Verdict.VERIFIED, f"{claim.assertion} — holds", evidence
    return (
        Verdict.CONTRADICTED,
        f"{claim.assertion} — the book says {claim.expected!r}, the library says {got!r}",
        evidence,
    )


def verify_perl_version(claim: Claim) -> Outcome:
    """The Perl the book assumes, against the Perl this machine ships."""
    minimum = claim.params["minimum"]
    got = system_perl_version()
    got_tuple = tuple(int(p) for p in got.split(".")[:2])
    detail = f"system perl -V:version -> {got}; the book's examples assume v{minimum}"
    evidence = Evidence(method="perl -V:version", detail=detail, result=got)
    if got_tuple >= tuple(int(p) for p in minimum.split(".")[:2]):
        return Verdict.VERIFIED, f"{claim.assertion} — holds", evidence
    return (
        Verdict.CONTRADICTED,
        f"{claim.assertion} — the book assumes v{minimum}, this machine's perl is {got}",
        evidence,
    )

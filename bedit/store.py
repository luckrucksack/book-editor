"""The book store: where the book's material lands, and the rail that keeps it there.

Everything the pipeline produces goes under one directory — the source PDF, its
text, the page images and word grids, the figures and their descriptions. The
rail is that the directory is inside the repository and that every write stays
inside it, so a mistyped `--out` cannot scatter half a book across the disk.

There is no git-ignore rail. The book is commissioned work and the author has
not copyrighted it, so its material belongs in the repository. If that ever
stops being true, the rail to reinstate is a `git check-ignore` on the target
path before every write, which is what this module used to do.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .errors import BookError

BOOK_DIR = "book"


def find_repo(start: Path | None = None) -> Path:
    """The checkout this code is running from."""
    here = (start or Path(__file__)).resolve()
    for candidate in [here, *here.parents]:
        if (candidate / ".git").exists():
            return candidate
    raise BookError(f"no git repository above {here}; bedit writes only inside a checkout")


@dataclass
class BookStore:
    """The directory holding the book, and nothing outside it."""

    root: Path
    repo: Path

    @classmethod
    def open(cls, root: str | Path | None = None, repo: str | Path | None = None) -> "BookStore":
        repo_path = Path(repo).resolve() if repo else find_repo()
        if root is None:
            root_path = repo_path / BOOK_DIR
        else:
            root_path = Path(root).expanduser()
            if not root_path.is_absolute():
                root_path = repo_path / root_path
            root_path = root_path.resolve()
        store = cls(root=root_path, repo=repo_path)
        store.assert_inside_repo()
        return store

    def relative(self, path: str | Path) -> str:
        target = (self.root / path).resolve()
        try:
            return str(target.relative_to(self.repo))
        except ValueError as exc:
            raise BookError(f"{target} is outside the repository {self.repo}") from exc

    def assert_inside_repo(self) -> None:
        if not self.root.is_relative_to(self.repo):
            raise BookError(
                f"refusing to write book material to {self.root}: it is outside the repository {self.repo}"
            )

    def path(self, relative: str | Path) -> Path:
        """A path inside the store, created, and checked before it is handed out."""
        target = (self.root / relative).resolve()
        if not target.is_relative_to(self.root):
            raise BookError(f"{target} escapes the book store {self.root}")
        target.parent.mkdir(parents=True, exist_ok=True)
        return target

    def write_bytes(self, relative: str | Path, data: bytes) -> Path:
        target = self.path(relative)
        target.write_bytes(data)
        return target

    def write_text(self, relative: str | Path, text: str) -> Path:
        target = self.path(relative)
        target.write_text(text, encoding="utf-8")
        return target

    def read_text(self, relative: str | Path) -> str:
        return (self.root / relative).read_text(encoding="utf-8")

    def exists(self, relative: str | Path) -> bool:
        return (self.root / relative).exists()

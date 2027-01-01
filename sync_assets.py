"""Copy the approved web assets only. Publication is a separate reviewed step."""
from pathlib import Path
import shutil
import subprocess
from site_paths import SITE

ASSETS = "daily.css daily.js feed.css feed.html feed.js highlights.js lowkey.png Pretendard-OFL.txt PretendardVariable.woff2 style.css".split()


def main():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=SITE, text=True).strip()

    if git("branch", "--show-current") != "gh-pages" or git("status", "--porcelain"):
        raise SystemExit("Expected a clean gh-pages working tree.")
    for name in ASSETS:
        src, dst = SITE.parent / name, SITE / name
        if src.is_symlink() or dst.is_symlink():
            raise SystemExit("Unexpected asset symlink")
        def content(p):
            raw = p.read_bytes()
            return raw if p.suffix in ('.png', '.woff2') else raw.replace(b'\r\n', b'\n')
        if not dst.exists() or content(src) != content(dst):
            shutil.copyfile(src, dst)
            print(name)


if __name__ == "__main__":
    main()

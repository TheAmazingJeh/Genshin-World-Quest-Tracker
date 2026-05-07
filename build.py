import subprocess
import sys
from pathlib import Path

def find_entry_point(project_root: Path) -> Path:
    candidates = [
        project_root / "main.py",
        project_root / "app.py",
        project_root / "WikiExtractor-Lite.py",
        project_root / "WikiExtractorLite.py"
    ]

    for candidate in candidates:
        if candidate.is_file():
            return candidate

    raise FileNotFoundError(
        "No entry point found. Create one of these files: "
        + ", ".join(str(p.name) for p in candidates)
    )


def main() -> None:
    project_root = Path(__file__).resolve().parent
    entry_point = find_entry_point(project_root)

    dist_dir = project_root / "dist"
    build_dir = project_root / "build"

    icon_path = project_root / "img" / "icon.ico"

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        "WikiExtractorLite",
        "--distpath",
        str(dist_dir),
        "--workpath",
        str(build_dir),
    ]

    if icon_path.exists():
        cmd.extend(["--icon", str(icon_path)])

    img_src = project_root / "img"
    separator = ";" if sys.platform == "win32" else ":"
    if img_src.exists():
        cmd.extend(["--add-data", f"{img_src}{separator}img"])

    cmd.append(str(entry_point))

    print(f"Running PyInstaller with command: {' '.join(cmd)}")
    
    subprocess.run(cmd, cwd=project_root, check=True)
    print(f"Built EXE from: {entry_point}")


if __name__ == "__main__":
    main()
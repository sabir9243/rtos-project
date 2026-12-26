import argparse
import pathlib
import shutil
import subprocess
import sys


ROOT = pathlib.Path(__file__).resolve().parents[1]


def run(command: list[str]) -> None:
    print("+", " ".join(str(part) for part in command), flush=True)
    subprocess.run([str(part) for part in command], cwd=ROOT, check=True)


def find_ninja() -> str:
    ninja = shutil.which("ninja")
    if ninja:
        return ninja
    try:
        import ninja

        module_file = pathlib.Path(ninja.__file__)
        candidate = module_file.parent / "ninja.exe"
        if candidate.is_file():
            return str(candidate)
    except ImportError:
        pass
    raise SystemExit("Ninja is required. Install tools/requirements.txt.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", "-b", dest="application", required=True)
    parser.add_argument("--board", "-B", default="pico-2")
    parser.add_argument("--soc", "-S", default="rp2350")
    parser.add_argument("--clean", action="store_true")
    args = parser.parse_args()

    application = ROOT / "builds" / args.application
    board = ROOT / "boards" / args.board
    soc = ROOT / "soc" / args.soc
    output = ROOT / "out" / args.application

    for label, path in (
        ("application", application),
        ("board", board),
        ("SoC", soc),
    ):
        if not path.is_dir():
            raise SystemExit(f"Unknown {label}: {path}")

    output.mkdir(parents=True, exist_ok=True)

    fragments = [
        soc / f"{args.soc}_defconfig",
        board / f"{args.board}_defconfig",
        application / "prj.conf",
    ]
    for optional in ("board.conf", "release.conf"):
        fragment = application / optional
        if fragment.is_file():
            fragments.append(fragment)

    for fragment in fragments:
        if not fragment.is_file():
            raise SystemExit(f"Missing configuration fragment: {fragment}")

    run([
        sys.executable,
        ROOT / "tools/kconfig/merge_config.py",
        "--kconfig",
        ROOT / "Kconfig",
        "--output",
        output / ".config",
        *fragments,
    ])

    run([
        sys.executable,
        ROOT / "tools/devicetree/gen_devicetree.py",
        "--board-dts",
        board / f"{args.board}.dts",
        "--soc-dts",
        soc,
        "--overlay",
        application / "app.overlay",
        "--bindings",
        ROOT / "dts/bindings",
        "--output",
        output,
    ])

    ninja = find_ninja()
    cmake = shutil.which("cmake")
    if not cmake:
        raise SystemExit("CMake is required.")

    command = [
        cmake,
        "-S", ROOT,
        "-B", output,
        "-G", "Ninja",
        "-DCMAKE_MAKE_PROGRAM=" + ninja,
        "-DCMAKE_TOOLCHAIN_FILE=" +
            str(ROOT / "cmake/toolchains/arm-none-eabi.cmake"),
        "-DAPPLICATION_DIR=" + str(application),
        "-DBOARD_DIR=" + str(board),
        "-DSOC_DIR=" + str(soc),
    ]
    run(command)
    run([cmake, "--build", str(output)])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

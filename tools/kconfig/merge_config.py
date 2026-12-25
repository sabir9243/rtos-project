import argparse
import pathlib
import sys


def merge_fragments(output: pathlib.Path, fragments: list[pathlib.Path]) -> None:
    values: dict[str, str] = {}

    for fragment in fragments:
        if not fragment.is_file():
            raise FileNotFoundError(f"Missing configuration fragment: {fragment}")
        for line in fragment.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            name, value = line.split("=", 1)
            values[name.strip()] = value.strip()

    lines = ["# Configuration produced by merge_config.py", "#"]
    lines.extend(f"{name}={values[name]}" for name in sorted(values))
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_autoconf(config_path: pathlib.Path, output: pathlib.Path) -> None:
    lines = [
        "#pragma once",
        "",
    ]

    for line in config_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        if value == "y":
            lines.append(f"#define {name} 1")
        elif value == "n":
            lines.append(f"#undef {name}")
        elif value.startswith('"') and value.endswith('"'):
            lines.append(f"#define {name} {value}")
        else:
            lines.append(f"#define {name} {value}")

    lines.append("")
    output.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--kconfig", required=True, type=pathlib.Path)
    parser.add_argument("--output", required=True, type=pathlib.Path)
    parser.add_argument("fragments", nargs="+", type=pathlib.Path)
    args = parser.parse_args()

    args.output.parent.mkdir(parents=True, exist_ok=True)

    try:
        import kconfiglib
    except ImportError:
        print(
            "kconfiglib is not installed; using ordered fragment merge. "
            "Install tools/requirements.txt for full Kconfig evaluation.",
            file=sys.stderr,
        )
        merge_fragments(args.output, args.fragments)
    else:
        try:
            kconfig = kconfiglib.Kconfig(str(args.kconfig), warn=False)
            for fragment in args.fragments:
                kconfig.load_config(str(fragment))
            kconfig.write_config(str(args.output))
        except Exception as error:
            raise RuntimeError(f"Kconfig evaluation failed: {error}") from error

    write_autoconf(args.output, args.output.with_name("autoconf.h"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


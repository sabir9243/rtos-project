import argparse
import pathlib
import re
from dataclasses import dataclass, field

try:
    from devicetree.dtlib import DT
except ImportError:
    DT = None


def sanitize_macro(value: str) -> str:
    return re.sub(r"[^A-Z0-9]", "_", value.upper())


def expand_includes(text: str, board_dir: pathlib.Path, soc_dir: pathlib.Path) -> str:
    pattern = re.compile(r"/include/\s*\"([^\"]+)\"\s*")

    def replace(match: re.Match[str]) -> str:
        name = match.group(1)
        candidates = (
            board_dir / name,
            soc_dir / name,
            soc_dir / "dtsi" / name,
        )
        for candidate in candidates:
            if candidate.is_file():
                included = candidate.read_text(encoding="utf-8")
                return expand_includes(included, board_dir, soc_dir)
        raise FileNotFoundError(f"Unable to resolve DTS include {name}")

    previous = ""
    while previous != text:
        previous = text
        text = pattern.sub(replace, text)
    return text


def strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    text = re.sub(r"//.*?$", "", text, flags=re.MULTILINE)
    return text


def matching_brace(text: str, opening: int) -> int:
    depth = 0
    in_string = False
    escaped = False
    for index in range(opening, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return index
    return -1


def merge_label_updates(text: str, overlay_text: str) -> str:
    overlay_text = strip_comments(overlay_text)
    label_pattern = re.compile(r"&([a-zA-Z_][\w-]*)\s*\{")

    for match in list(label_pattern.finditer(overlay_text)):
        label = match.group(1)
        opening = match.end() - 1
        closing = matching_brace(overlay_text, opening)
        if closing < 0:
            continue
        update_content = overlay_text[match.end():closing].strip()

        node_pattern = re.compile(
            rf"(?m)(?P<label>{re.escape(label)}\s*:)(?:\s*[^{{;]+)?\s*\{{"
        )
        node_match = node_pattern.search(text)
        if not node_match:
            continue

        node_opening = node_match.end() - 1
        node_closing = matching_brace(text, node_opening)
        if node_closing < 0:
            continue

        node_content = text[node_opening + 1:node_closing]
        for property_match in re.finditer(
            r"(?m)^\s*([a-zA-Z_][\w,-]*)\s*(?:=\s*(.*?))?\s*;",
            update_content,
        ):
            property_name = property_match.group(1)
            property_value = property_match.group(2)

            property_pattern = re.compile(
                rf"(?m)^\s*{re.escape(property_name)}\s*(?:=.*?)?\s*;"
            )
            if property_pattern.search(node_content):
                node_content = property_pattern.sub(
                    (
                        f"{property_name} = {property_value};"
                        if property_value
                        else property_name + ";"
                    ).strip(),
                    node_content,
                    count=1,
                )
            else:
                node_content = (
                    node_content.rstrip()
                    + "\n            "
                    + (
                        f"{property_name} = {property_value};"
                        if property_value
                        else property_name + ";"
                    )
                )

        text = (
            text[:node_opening + 1]
            + node_content
            + text[node_closing:]
        )

    text = label_pattern.sub("", text)
    return text


def extract_overlay_root_content(overlay_text: str) -> list[str]:
    overlay_text = strip_comments(overlay_text)
    content: list[str] = []
    root_pattern = re.compile(r"/\s*\{")

    for match in root_pattern.finditer(overlay_text):
        opening = match.end() - 1
        closing = matching_brace(overlay_text, opening)
        if closing >= 0:
            content.append(overlay_text[match.end():closing].strip())

    return content


def merge_root_blocks(text: str) -> str:
    root_pattern = re.compile(r"/\s*\{")
    root_content: list[str] = []
    matches = list(root_pattern.finditer(text))

    if not matches:
        return text

    first_opening = matches[0].end() - 1
    prefix_parts: list[str] = []
    consumed_until = 0

    for match in matches:
        opening = match.end() - 1
        closing = matching_brace(text, opening)
        if closing < 0:
            continue

        prefix_parts.append(text[consumed_until:match.start()])
        root_content.append(text[match.end():closing].strip())
        consumed_until = closing + 1

    if first_opening < len(text):
        suffix = text[consumed_until:]
    else:
        suffix = ""

    merged_prefix = "".join(
        part for part in prefix_parts
        if "/dts-v1/;" not in part
    ).strip()
    merged_prefix = re.sub(r"(?m)^/dts-v1/;\s*", "", merged_prefix)

    merged_root = "/ {\n"
    for content in root_content:
        if content:
            merged_root += "\n" + content + "\n"
    merged_root += "};\n"

    suffix = re.sub(r"(?m)^/dts-v1/;\s*", "", suffix)
    return ("/dts-v1/;\n\n" + merged_prefix + "\n" + merged_root + suffix).strip() + "\n"


def remove_nested_blocks(text: str) -> str:
    result: list[str] = []
    index = 0
    while index < len(text):
        opening = text.find("{", index)
        if opening < 0:
            result.append(text[index:])
            break
        result.append(text[index:opening])
        closing = matching_brace(text, opening)
        if closing < 0:
            result.append(text[opening:])
            break
        index = closing + 1
    return "\n".join(result)


def parse_property_values(value: str) -> list[str]:
    value = value.strip()
    strings = re.findall(r'"([^"]*)"', value)
    if strings:
        return strings

    integers = re.findall(r"<([^>]*)>", value)
    if integers:
        tokens: list[str] = []
        for token in re.findall(r"&?[A-Za-z_][\w.-]*|0x[0-9A-Fa-f]+|\d+", integers[0]):
            tokens.append(token.removeprefix("&"))
        return tokens

    if re.fullmatch(r"(?:0x)?[0-9A-Fa-f]+", value):
        return [value]
    if value in ("okay", "disabled", "reserved", "fail"):
        return [value]
    return [value]


def parse_cells(value: str) -> list[int]:
    values: list[int] = []
    for token in re.findall(r"(?<![A-Za-z0-9])(?:0x[0-9A-Fa-f]+|\d+)(?![A-Za-z0-9])", value):
        values.append(int(token, 0))
    return values


@dataclass
class DeviceNode:
    name: str
    label: str = ""
    unit_address: str = ""
    parent: str = "/"
    properties: dict[str, list[str]] = field(default_factory=dict)

    @property
    def macro_name(self) -> str:
        identity = self.label or self.name
        if self.unit_address:
            identity += "_" + self.unit_address
        else:
            identity += "_" + sanitize_macro(self.parent)
        return "DT_N_" + sanitize_macro(identity)


def find_direct_properties(content: str) -> dict[str, list[str]]:
    properties: dict[str, list[str]] = {}
    direct = remove_nested_blocks(content)
    for match in re.finditer(
        r"(?m)^\s*([a-zA-Z_][\w,-]*)\s*(?:=\s*(.*?))?\s*;",
        direct,
    ):
        name = match.group(1)
        value = match.group(2)
        properties[name] = parse_property_values(value or "")
    return properties


def parse_overlay_label_updates(text: str) -> dict[str, dict[str, list[str]]]:
    updates: dict[str, dict[str, list[str]]] = {}
    pattern = re.compile(r"&([a-zA-Z_][\w-]*)\s*\{")
    for match in pattern.finditer(text):
        closing = matching_brace(text, match.end() - 1)
        if closing < 0:
            continue
        label = match.group(1)
        content = text[match.end():closing]
        updates.setdefault(label, {}).update(find_direct_properties(content))
    return updates


def parse_nodes(text: str) -> dict[str, DeviceNode]:
    nodes: dict[str, DeviceNode] = {}
    labels: dict[str, DeviceNode] = {}
    stack: list[DeviceNode] = []

    root = DeviceNode(name="/", label="")
    nodes["/"] = root
    stack.append(root)

    pattern = re.compile(
        r"(?P<label>[a-zA-Z_][\w-]*)\s*:\s*"
        r"(?P<name>[a-zA-Z_][\w,.-]*)(?:@(?P<unit>[0-9A-Fa-f]+))?\s*\{"
        r"|(?P<root>/)\s*\{"
    )

    for match in pattern.finditer(text):
        if match.group("root"):
            opening = match.end() - 1
            closing = matching_brace(text, opening)
            if closing >= 0:
                root.properties.update(find_direct_properties(text[opening + 1:closing]))
            continue

        label = match.group("label") or ""
        name = match.group("name")
        unit = match.group("unit") or ""
        opening = match.end() - 1
        closing = matching_brace(text, opening)
        if closing < 0:
            continue

        parent = "/"
        for candidate in sorted(nodes.values(), key=lambda item: len(item.name), reverse=True):
            if text.find(candidate.name, 0, match.start()) >= 0:
                parent = candidate.parent + "/" + candidate.name
                break

        node = DeviceNode(
            name=name,
            label=label,
            unit_address=unit,
            parent=parent,
            properties=find_direct_properties(text[opening + 1:closing]),
        )
        key = f"{parent}/{name}"
        if unit:
            key += f"@{unit}"
        nodes[key] = node
        if label:
            labels[label] = node

    for label, properties in parse_overlay_label_updates(text).items():
        node = labels.get(label)
        if node:
            node.properties.update(properties)

    return labels


def pinctrl_drive_strength(drive_strength: int) -> int:
    return {
        2: 0,
        4: 1,
        8: 2,
        12: 3,
    }.get(drive_strength, 1)


def write_pinctrl_states_header(
    output: pathlib.Path,
    labels: dict[str, DeviceNode],
) -> list[str]:
    state_names: list[str] = []
    lines = [
        "#pragma once",
        "",
        "/* Generated pinctrl states from the resolved Devicetree. */",
        "#include \"pinctrl.h\"",
        "",
    ]

    for label, node in sorted(labels.items()):
        properties = node.properties
        if "pins" not in properties or "function" not in properties:
            continue

        pins = parse_cells(" ".join(properties["pins"]))
        functions = parse_cells(" ".join(properties["function"]))
        if not pins or not functions:
            continue

        upper_name = sanitize_macro(label)
        lower_name = upper_name.lower()
        function = functions[0]

        bias = "PINCTRL_BIAS_NONE"
        if "bias-pull-up" in properties:
            bias = "PINCTRL_BIAS_PULL_UP"
        elif "bias-pull-down" in properties:
            bias = "PINCTRL_BIAS_PULL_DOWN"
        elif "bus-keeper" in properties:
            bias = "PINCTRL_BIAS_BUS_KEEPER"

        drive_values = parse_cells(
            " ".join(properties.get("drive-strength", ["4"]))
        )
        drive_strength = pinctrl_drive_strength(
            drive_values[0] if drive_values else 4
        )

        flags: list[str] = []
        if "input-enable" in properties:
            flags.append("PINCTRL_INPUT_ENABLE")
        if "output-disable" in properties:
            flags.append("PINCTRL_OUTPUT_DISABLE")
        if "open-drain" in properties:
            flags.append("PINCTRL_OPEN_DRAIN")
        if "slew-fast" in properties:
            flags.append("PINCTRL_SLEW_FAST")
        if "schmitt-enable" in properties:
            flags.append("PINCTRL_SCHMITT_ENABLE")

        flags_expression = " | ".join(flags) if flags else "0U"

        lines.append(
            f"static const struct pinctrl_config "
            f"dt_pinctrl_{lower_name}_configs[] = {{"
        )
        for pin in pins:
            lines.append(
                "    " + "PINCTRL_CONFIG_INIT("
                f"{pin}, {function}, {bias}, "
                f"{drive_strength}, {flags_expression}"
                "),"
            )
        lines.append("};")
        lines.append("")
        lines.append(
            f"static const struct pinctrl_state "
            f"dt_pinctrl_{lower_name}_state = {{"
        )
        lines.append(
            f"    .configs = dt_pinctrl_{lower_name}_configs,"
        )
        lines.append(f"    .count = {len(pins)}U,")
        lines.append("};")
        lines.append("")
        lines.append(
            f"#define PINCTRL_STATE_{upper_name} "
            f"(&dt_pinctrl_{lower_name}_state)"
        )
        lines.append(
            f"#define PINCTRL_APPLY_{upper_name}() "
            f"pinctrl_configure_state(PINCTRL_STATE_{upper_name})"
        )
        lines.append("")
        state_names.append(upper_name)

    (output / "pinctrl_states.h").write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )
    return state_names


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--board-dts", required=True, type=pathlib.Path)
    parser.add_argument("--overlay", required=True, type=pathlib.Path)
    parser.add_argument("--bindings", required=True, type=pathlib.Path)
    parser.add_argument("--soc-dts", type=pathlib.Path)
    parser.add_argument("--output", required=True, type=pathlib.Path)
    args = parser.parse_args()

    if not args.board_dts.is_file():
        raise FileNotFoundError(f"Missing board DTS: {args.board_dts}")
    if not args.overlay.is_file():
        raise FileNotFoundError(f"Missing application overlay: {args.overlay}")

    args.output.mkdir(parents=True, exist_ok=True)

    overlay_text = args.overlay.read_text(encoding="utf-8")
    soc_dir = args.soc_dts or args.board_dts.parent

    if DT is None:
        raise RuntimeError(
            "The devicetree package is required. "
            "Install devicetree via tools/requirements.txt."
        )

    base_dt = DT(
        str(args.board_dts),
        include_path=(str(args.board_dts.parent), str(soc_dir)),
        force=True,
    )
    resolved_text = str(base_dt.root)
    resolved_text = merge_label_updates(resolved_text, overlay_text)

    overlay_root_content = extract_overlay_root_content(overlay_text)
    for root_content in overlay_root_content:
        if root_content:
            root_opening = resolved_text.find("{")
            root_closing = matching_brace(resolved_text, root_opening)
            if root_opening < 0 or root_closing < 0:
                raise RuntimeError("Could not merge application root overlay")
            resolved_text = (
                resolved_text[:root_closing]
                + "\n"
                + root_content
                + "\n"
                + resolved_text[root_closing:]
            )

    resolved_text = "/dts-v1/;\n\n" + resolved_text

    resolved = args.output / "resolved.dts"
    resolved.write_text(resolved_text + "\n", encoding="utf-8")

    DT(
        str(resolved),
        include_path=(str(args.output),),
        force=True,
    )

    labels = parse_nodes(resolved_text)
    write_pinctrl_states_header(args.output, labels)
    lines = [
        "#pragma once",
        "/* Generated by tools/devicetree/gen_devicetree.py */",
        "#include \"pinctrl_states.h\"",
        "",
    ]

    lines.append("#define DT_CAT(a, b) DT_CAT1(a, b)")
    lines.append("#define DT_CAT1(a, b) a##b")
    lines.append("#define DT_ALIAS(name) DT_ALIAS_##name")
    lines.append("#define DT_NODELABEL(name) DT_NODELABEL_##name")
    lines.append("#define DT_REG_ADDR(node) DT_CAT(node, _REG_ADDR)")
    lines.append("#define DT_REG_SIZE(node) DT_CAT(node, _REG_SIZE)")
    lines.append("#define DT_GPIO_PIN(node) DT_CAT(node, _GPIO_PIN)")
    lines.append("#define DT_PROP_reg(node) DT_CAT(node, _REG_ADDR)")
    lines.append("#define DT_PROP_gpios(node) DT_CAT(node, _GPIO_PIN)")
    lines.append("#define DT_PROP_status(node) DT_CAT(node, _PROP_STATUS)")
    lines.append("#define DT_PROP_label(node) DT_CAT(node, _PROP_LABEL)")
    lines.append("#define DT_PROP_compatible(node) DT_CAT(node, _PROP_COMPATIBLE)")
    lines.append("#define DT_PROP(node, prop) DT_CAT(DT_PROP_, prop)(node)")
    lines.append("")

    for label, node in sorted(labels.items()):
        node_macro = node.macro_name
        lines.append(f"#define DT_NODELABEL_{sanitize_macro(label)} {node_macro}")
        lines.append(f"#define DT_ALIAS_{sanitize_macro(label)} {node_macro}")

        properties = node.properties
        compatibles = properties.get("compatible", [])
        for compatible in compatibles:
            lines.append(
                f"#define DT_COMPAT_{sanitize_macro(compatible)} 1"
            )

        reg = properties.get("reg", [])
        reg_cells = parse_cells(" ".join(reg))
        if reg_cells:
            lines.append(f"#define {node_macro}_REG_ADDR 0x{reg_cells[0]:08X}")
            if len(reg_cells) > 1:
                lines.append(f"#define {node_macro}_REG_SIZE 0x{reg_cells[1]:08X}")

        gpios = properties.get("gpios", [])
        gpio_cells = parse_cells(" ".join(gpios))
        if gpio_cells:
            lines.append(f"#define {node_macro}_GPIO_PIN {gpio_cells[0]}")
            if len(gpio_cells) > 1:
                lines.append(f"#define {node_macro}_GPIO_FLAGS {gpio_cells[1]}")

        for property_name, values in properties.items():
            macro_suffix = sanitize_macro(property_name)
            if property_name == "status":
                lines.append(
                    f"#define {node_macro}_PROP_STATUS \"{values[0]}\""
                )
            elif property_name == "label":
                lines.append(
                    f"#define {node_macro}_PROP_LABEL \"{values[0]}\""
                )
            elif property_name in (
                "clock-frequency",
                "sample-rate-hz",
                "bus-width",
            ):
                integer_values = parse_cells(" ".join(values))
                if integer_values:
                    macro = property_name.upper().replace("-", "_")
                    lines.append(
                        f"#define {node_macro}_{macro} {integer_values[0]}"
                    )
                    lines.append(
                        f"#define {node_macro}_PROP_{macro_suffix} "
                        f"{integer_values[0]}"
                    )
            elif property_name == "compatible":
                lines.append(
                    f"#define {node_macro}_PROP_COMPATIBLE "
                    f"\"{'\",\"'.join(values)}\""
                )
            elif property_name == "reg":
                continue
            elif property_name == "gpios":
                lines.append(
                    f"#define {node_macro}_PROP_GPIOS {gpio_cells[0] if gpio_cells else 0}"
                )
            else:
                integer_values = parse_cells(" ".join(values))
                if integer_values:
                    lines.append(
                        f"#define {node_macro}_PROP_{macro_suffix} "
                        f"{integer_values[0]}"
                    )
                else:
                    lines.append(
                        f"#define {node_macro}_PROP_{macro_suffix} "
                        f"\"{values[0]}\""
                    )

        lines.append("")

    (args.output / "devicetree_generated.h").write_text(
        "\n".join(lines) + "\n",
        encoding="utf-8",
    )

    print(
        f"Generated {args.output / 'resolved.dts'} and "
        f"{args.output / 'devicetree_generated.h'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


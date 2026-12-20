#!/usr/bin/env python3


import json
import re
import sys
from typing import Literal, assert_never


def main():
    try:
        with open("api.json", "rb") as f:
            api = json.load(f)
    except FileNotFoundError:
        print(
            "Please download api.json from https://github.com/PaulSonOfLars/telegram-bot-api-spec",
            file=sys.stderr,
        )
        return

    print("// Paste this into client.go")
    print()
    print("func NewClient(conf *Config, db *Database) *Client {")
    print("\tc := &Client{")
    print("\t\t...")

    update_type_is_message: list[str] = []
    max_length = 0
    for i in api["types"]["Update"]["fields"]:
        if "Message" in i["types"]:
            field = go_escape_string(i["name"])
            update_type_is_message.append(field)
            max_length = max(max_length, len(field))

    print("\t\tupdateTypeIsMessage: map[string]struct{}{")
    for t in update_type_is_message:
        print(f'\t\t\t"{t}":{" " * (max_length - len(t))} {{}},')
    print("\t\t},")

    echo_update_type: list[tuple[str, Literal["", "edited_message", "message"]]] = []
    max_length = 0
    for k, v in api["methods"].items():
        method, update_type = None, None
        if "Message" in v["returns"] or "Array of Message" in v["returns"]:
            if k == "getUserPersonalChatMessages":
                continue
            method = go_escape_string(k)
            update_type = (
                "edited_message"
                if any("edited Message" in d for d in v["description"])
                else "message"
            )
        elif "MessageId" in v["returns"] or "Array of MessageId" in v["returns"]:
            method, update_type = go_escape_string(k), ""
        else:
            continue
        max_length = max(max_length, len(method))
        echo_update_type.append((method, update_type))

    print("\t\techoUpdateType: map[string]string{")
    for m, t in echo_update_type:
        # Check if the method names looks like what we expect them to be
        match t:
            case "":
                if m not in {"forwardMessages", "copyMessage", "copyMessages"}:
                    raise ValueError(
                        f"A new method {m} appeared. Need to update the code to process it."
                    )
            case "message":
                if re.match("send[A-Z]|forwardMessage$|setGameScore$", m) is None:
                    raise ValueError(
                        f"A new method {m} appeared. Need to update the code to process it."
                    )
            case "edited_message":
                if re.match("edit[A-Z]|stopMessageLiveLocation$", m) is None:
                    raise ValueError(
                        f"A new method {m} appeared. Need to update the code to process it."
                    )
            case _:
                assert_never(t)
        comment = (
            " // We don't generate local echo update, but we rate-limit outgoing requests."
            if m == "forwardMessages"
            else ""
        )
        print(f'\t\t\t"{m}":{" " * (max_length - len(m))} "{t}",{comment}')
    print("\t\t},")

    print("\t\t...")
    print("}")
    print()
    print("// Paste this into client.go")


def go_escape_string(s: str) -> str:
    ESCAPE_TABLE = {
        "\\": "\\\\",
        "\a": "\\a",
        "\b": "\\b",
        "\f": "\\f",
        "\n": "\\n",
        "\r": "\\r",
        "\t": "\\t",
        "\v": "\\v",
        '"': '\\"',
    }

    def go_escape_char(c: str) -> str:
        if c in ESCAPE_TABLE:
            return ESCAPE_TABLE[c]
        if c.isprintable():
            return c
        o = ord(c)
        if o < 0x100:
            return f"\\x{o:02x}"
        if o < 0x10000:
            return f"\\u{o:04x}"
        return f"\\U{o:08x}"

    return "".join(map(go_escape_char, s))


if __name__ == "__main__":
    main()

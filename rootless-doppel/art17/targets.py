#!/usr/bin/env python3
"""Emit fixed boot-method descriptors for review, never from installed app data."""
import json
import re
import sys
from pathlib import Path


def descriptor(name):
    if name.endswith("[]"):
        return "[" + descriptor(name[:-2])
    return {"void": "V", "boolean": "Z", "byte": "B", "short": "S", "int": "I",
            "long": "J", "char": "C", "float": "F", "double": "D"}.get(
                name, "L" + name.replace(".", "/") + ";")


def targets(hooks, flags):
    restricted = set()
    for line in flags:
        key, *access = line.rstrip().split(",")
        if "blocked" in access or any(a.startswith("max-target-") for a in access):
            restricted.add(key)
    for hook in hooks:
        name = hook.get("methodName")
        if (hook.get("optional") or not name or name.startswith("#") or ":" in name or not hook.get("returnType")
                or not hook["minSdk"] <= 37 <= hook.get("maxSdk", 999)
                or not hook.get("enabled", True)):
            continue
        cls = hook["className"]
        if cls == "android.content.pm.PackageManager":
            cls = "android.app.ApplicationPackageManager"
        args = "".join(map(descriptor, hook["parameterTypes"]))
        key = descriptor(cls) + "->" + name + "(" + args + ")" + descriptor(hook["returnType"])
        if key in restricted:
            yield key


if __name__ == "__main__":
    source = Path(sys.argv[1]).read_text().split("*/", 1)[-1]
    definitions = json.loads(re.sub(r"^\s*//.*", "", source, flags=re.M))
    with open(sys.argv[2]) as stream:
        for signature in sorted(set(targets(definitions, stream))):
            print('            "' + signature + '",')

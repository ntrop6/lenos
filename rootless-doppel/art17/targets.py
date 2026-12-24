#!/usr/bin/env python3
"""Emit fixed boot-method descriptors for review, never from installed app data."""
import json
import re
import sys
from pathlib import Path

# Additional built-ins observed failing on CP2A, including optional definitions
# whose fallback selects an abstract PackageManager declaration.
REVIEWED = {
    "Context.sendOrderedBroadcastAsUser.op.options/hidden",
    "Context.sendOrderedBroadcast.op/hidden",
    "Instrumentation.execStartActivitiesAsUser/hidden",
    "Instrumentation.execStartActivitiesAsUser/speech",
    "SystemSensorManager.SensorEventQueue.dispatchSensorEvent",
    "SystemSensorManager.SensorEventQueue.dispatchAdditionalInfoEvent",
    "SystemSensorManager.TriggerEventQueue.dispatchSensorEvent",
    *("PackageManager." + name for name in (
        "getApplicationInfoAsUser", "getApplicationInfoAsUser/analytics",
        "getHomeActivities", "getKeySetByAlias", "getPackageInfoAsUser",
        "getPackageInfoAsUser/identifiers", "getPackageUidAsUser", "getPackageUidAsUser/int",
        "getSigningKeySet", "isPackageAvailable", "isPackageSuspendedForUser",
        "isSignedBy", "isSignedByExactly", "queryBroadcastReceiversAsUser",
        "queryIntentActivitiesAsUser", "queryIntentContentProvidersAsUser",
        "queryIntentServicesAsUser", "queryIntentServicesAsUser/identifiers",
        "resolveActivityAsUser", "resolveContentProviderAsUser",
        "resolveContentProviderAsUser/identifiers")),
}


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
        reviewed = hook.get("collection") == "Privacy" and hook["name"] in REVIEWED
        result = hook.get("returnType")
        if reviewed and not result:
            result = {"execStartActivitiesAsUser": "int", "sendOrderedBroadcast": "void",
                      "sendOrderedBroadcastAsUser": "void"}[name]
        if ((hook.get("optional") and not reviewed) or not name or name.startswith("#") or ":" in name or not result
                or not hook["minSdk"] <= 37 <= hook.get("maxSdk", 999)
                or not hook.get("enabled", True)):
            continue
        cls = hook["className"]
        if cls == "android.content.pm.PackageManager":
            cls = "android.app.ApplicationPackageManager"
        args = "".join(map(descriptor, hook["parameterTypes"]))
        key = descriptor(cls) + "->" + name + "(" + args + ")" + descriptor(result)
        if key in restricted:
            yield key


if __name__ == "__main__":
    source = Path(sys.argv[1]).read_text().split("*/", 1)[-1]
    definitions = json.loads(re.sub(r"^\s*//.*", "", source, flags=re.M))
    with open(sys.argv[2]) as stream:
        for signature in sorted(set(targets(definitions, stream))):
            print('            "' + signature + '",')

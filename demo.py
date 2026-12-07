"""Reproducible demo of the non-LLM layers: read tools, dry-run writes, guard.

Run from inside netclaw_lab/ with the lab containers up:
    python demo.py | tee ../results/demo_output.txt
"""
from datetime import datetime

import lab
import write_ops


def show(title, fn, *args):
    print(f"\n=== {title} ===")
    try:
        print(fn(*args))
    except Exception as e:  # guard refusals land here
        print(f"BLOCKED/ERROR: {e}")


print("Lab demo run at", datetime.now().isoformat(timespec="seconds"))

show("READ  enabled interfaces on srl", lab.get_interfaces, "srl")
show("READ  BGP summary on frr", lab.get_bgp_summary, "frr")
show("READ  BGP summary on sonic", lab.get_bgp_summary, "sonic")

show("WRITE dry run: BGP neighbor on frr", write_ops.set_bgp_neighbor, "frr", 65001, "10.0.0.2", 65002, True)
show("WRITE dry run: BGP neighbor on srl (candidate + diff, discarded)", write_ops.set_bgp_neighbor, "srl", 65001, "10.0.0.1", 65002, True)

show("GUARD  protected interface mgmt0 (must be blocked)", write_ops.set_interface_state, "srl", "mgmt0", "down", True)
show("GUARD  disallowed ASN 99999 (must be blocked)", write_ops.set_bgp_neighbor, "frr", 99999, "10.0.0.2", 65002, True)
show("GUARD  unknown device router9 (must be blocked)", write_ops.set_bgp_neighbor, "router9", 65001, "10.0.0.2", 65002, True)

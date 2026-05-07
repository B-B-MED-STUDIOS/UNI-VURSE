#!/usr/bin/env python3
"""
Seed the sovereign ecosystem with the Hunter Region scenario.
Run after starting main.py:
    python data/seed.py
"""
import json, httpx

BASE = "http://localhost:8000"

with open("data/hunter_scenario.json") as f:
    scenario = json.load(f)

print(f"Seeding scenario: {scenario['scenario']}\n")

for event in scenario["events"]:
    r = httpx.post(f"{BASE}/epic/event", json=event)
    print(f"  EVENT {event['node_id']} [{event['event_type']}] → {r.json()}")

for alloc in scenario["allocations"]:
    r = httpx.post(f"{BASE}/epic/allocate", json=alloc)
    print(f"  ALLOC {alloc['from_node']}→{alloc['to_node']} [{alloc['resource_type']}] → {r.json()}")

for route in scenario["routes_to_test"]:
    r = httpx.get(f"{BASE}/epic/route/{route['from']}/{route['to']}")
    print(f"  ROUTE {route['from']}→{route['to']} → {r.json()}")

print("\nSeed complete. Open http://localhost:8000/worldview/ for the console.")

import json
from neo4j import GraphDatabase

driver = GraphDatabase.driver("bolt://192.168.80.211:7687", auth=("neo4j", "darwin2026"))

with open("/app/darwin_graph_v5d_completed.json") as f:
    graph = json.load(f)
with open("/app/farms_for_neo4j.json") as f:
    farms = json.load(f)
with open("/app/darwin_synonym_equivalences_v5d.json") as f:
    synonyms = json.load(f)

class_to_signal = graph["class_to_signal_type"]
entity_signal_classes = graph["entity_signal_to_classes"]

with driver.session() as s:
    s.run("MATCH (n) DETACH DELETE n")
    print("Cleaned.")

    # 1. SignalType
    signal_types = sorted(set(class_to_signal.values()))
    for st in signal_types:
        s.run("MERGE (s:SignalType {name: $name})", name=st)
    print(f"SignalType: {len(signal_types)}")

    # 2. DarwinClass + IS_TYPE
    for cls_name, sig_type in class_to_signal.items():
        s.run(
            "MERGE (d:DarwinClass {name: $name}) "
            "SET d.signal_type = $st "
            "WITH d MATCH (s:SignalType {name: $st}) "
            "MERGE (d)-[:IS_TYPE]->(s)",
            name=cls_name, st=sig_type,
        )
    print(f"DarwinClass: {len(class_to_signal)}")

    # 3. EntityType + HAS_CLASS
    hc = 0
    for entity_name, signals in entity_signal_classes.items():
        s.run("MERGE (e:EntityType {name: $name})", name=entity_name)
        for signal_type, classes in signals.items():
            for cls_name in classes:
                s.run(
                    "MATCH (e:EntityType {name: $e}), (d:DarwinClass {name: $c}) "
                    "MERGE (e)-[:HAS_CLASS {signal_type: $s}]->(d)",
                    e=entity_name, c=cls_name, s=signal_type,
                )
                hc += 1
    print(f"EntityType: {len(entity_signal_classes)}, HAS_CLASS: {hc}")

    # 4. Farm + HAS_TAG
    ht = 0
    for fd in farms:
        s.run(
            "MERGE (f:Farm {name: $n}) SET f.technology=$t, f.n_tags=$nt, f.n_classes=$nc",
            n=fd["farm"], t=fd["technology"], nt=fd["n_tags"], nc=fd["n_classes"],
        )
        for cls_name, n_tags in fd["classes"].items():
            s.run(
                "MATCH (f:Farm {name: $f}), (d:DarwinClass {name: $c}) "
                "MERGE (f)-[:HAS_TAG {n_tags: $n}]->(d)",
                f=fd["farm"], c=cls_name, n=n_tags,
            )
            ht += 1
    print(f"Farm: {len(farms)}, HAS_TAG: {ht}")

    # 5. EQUIVALENT
    eq = 0
    if "groups" in synonyms:
        for g in synonyms["groups"]:
            canonical = g.get("canonical") or g.get("kept")
            aliases = g.get("aliases") or g.get("removed", [])
            reason = g.get("reason", "synonym")
            for alias in aliases:
                s.run(
                    "MATCH (a:DarwinClass {name: $a}), (c:DarwinClass {name: $c}) "
                    "MERGE (a)-[:EQUIVALENT {reason: $r}]->(c)",
                    a=alias, c=canonical, r=reason,
                )
                eq += 1
    print(f"EQUIVALENT: {eq}")

    # Verify
    result = s.run("MATCH (n) RETURN labels(n)[0] AS l, count(n) AS c ORDER BY c DESC")
    print("\n--- Verification ---")
    for r in result:
        print(f"  {r['l']}: {r['c']}")

driver.close()
print("\nDone!")

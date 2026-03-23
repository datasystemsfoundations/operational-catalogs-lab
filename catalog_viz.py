"""
REST Catalog Visualizer — renders catalog architectures, wire protocols,
vendor comparisons, and data flow diagrams using graphviz.
"""

from __future__ import annotations
import subprocess
import shutil
import os


def _render_dot(dot_src: str, filename: str, output_dir: str, fmt: str = "png") -> str:
    dot_path = os.path.join(output_dir, f"{filename}.dot")
    img_path = os.path.join(output_dir, f"{filename}.{fmt}")
    with open(dot_path, "w") as f:
        f.write(dot_src)
    if shutil.which("dot"):
        subprocess.run(["dot", f"-T{fmt}", dot_path, "-o", img_path],
                       check=True, capture_output=True)
        return img_path
    return dot_path


def render_hive_vs_rest(
    filename: str = "hive_vs_rest",
    output_dir: str = ".",
) -> str:
    """Render Hive Metastore vs REST Catalog data flow."""
    dot = ['digraph HiveVsRest {']
    dot.append('    rankdir=TB;')
    dot.append('    node [fontname="Courier", fontsize=9];')
    dot.append('    labelloc="t"; label="Hive Metastore vs Iceberg REST Catalog"; '
               'fontsize=13; fontname="Helvetica Bold";')

    # Hive side
    dot.append('    subgraph cluster_hive {')
    dot.append('        label="Hive Metastore (legacy)"; style=rounded; color=red; fontsize=11;')
    dot.append('        h_engine [shape=box, style="filled,rounded", fillcolor=lightyellow, '
               'label="Query Engine\\n(Spark/Trino)"];')
    dot.append('        h_hms [shape=box, style=filled, fillcolor=salmon, '
               'label="Hive Metastore\\n(Thrift RPC)\\n──────────\\n'
               'Stores: DB, table,\\npartition metadata\\n'
               'ALL in PostgreSQL/MySQL"];')
    dot.append('        h_s3 [shape=folder, style=filled, fillcolor=gray90, '
               'label="S3 / HDFS\\n(data files)"];')
    dot.append('        h_engine -> h_hms [label="  Thrift RPC:\\n  list partitions\\n  '
               'get table location", color=red, style=bold];')
    dot.append('        h_hms -> h_s3 [label="  HMS returns\\n  file paths", style=dashed];')
    dot.append('        h_engine -> h_s3 [label="  read data files", color=blue];')
    dot.append('        h_note [shape=plaintext, label='
               '"Problem: HMS is the bottleneck.\\n'
               'ALL metadata flows through it.\\n'
               'Partition listing = O(N) RPC calls."];')
    dot.append('    }')

    # REST side
    dot.append('    subgraph cluster_rest {')
    dot.append('        label="Iceberg REST Catalog"; style=rounded; color=blue; fontsize=11;')
    dot.append('        r_engine [shape=box, style="filled,rounded", fillcolor=lightyellow, '
               'label="Query Engine\\n(Spark/Trino/Flink)"];')
    dot.append('        r_rest [shape=box, style=filled, fillcolor=lightblue, '
               'label="REST Catalog\\n(HTTP gateway)\\n──────────\\n'
               'Thin: returns pointer\\nto metadata.json\\n'
               'NOT the metadata itself"];')
    dot.append('        r_s3 [shape=folder, style=filled, fillcolor=gray90, '
               'label="S3 / GCS\\n(metadata.json +\\nmanifests + data)"];')
    dot.append('        r_engine -> r_rest [label="  GET /tables/t\\n  → metadata location", '
               'color=blue];')
    dot.append('        r_rest -> r_engine [label="  {metadata-location:\\n  s3://...metadata.json}", '
               'color=blue, style=dashed];')
    dot.append('        r_engine -> r_s3 [label="  read metadata.json\\n  read manifests\\n  '
               'read data files", color=darkgreen, style=bold];')
    dot.append('        r_note [shape=plaintext, label='
               '"Key: REST catalog is THIN.\\n'
               'Heavy reads go to S3 directly.\\n'
               'Catalog is not the bottleneck."];')
    dot.append('    }')

    dot.append('}')
    return _render_dot("\n".join(dot), filename, output_dir)


def render_rest_wire_protocol(
    filename: str = "wire_protocol",
    output_dir: str = ".",
) -> str:
    """Render the REST catalog wire protocol sequence."""
    dot = ['digraph WireProtocol {']
    dot.append('    rankdir=LR;')
    dot.append('    node [fontname="Courier", fontsize=9];')
    dot.append('    labelloc="t"; label="Iceberg REST Catalog: Wire Protocol"; '
               'fontsize=13; fontname="Helvetica Bold";')

    dot.append('    engine [shape=box, style="filled,rounded", fillcolor=lightyellow, '
               'label="Query\\nEngine"];')
    dot.append('    catalog [shape=box, style="filled,rounded", fillcolor=lightblue, '
               'label="REST\\nCatalog"];')
    dot.append('    s3 [shape=folder, style=filled, fillcolor=gray90, '
               'label="Object\\nStore"];')

    # Sequence
    dot.append('    subgraph cluster_seq {')
    dot.append('        label="Request Sequence"; style=rounded; color=gray;')
    dot.append('        s1 [shape=box, style=filled, fillcolor=lightyellow, '
               'label="1. GET /v1/config\\n→ {defaults, overrides}"];')
    dot.append('        s2 [shape=box, style=filled, fillcolor=lightyellow, '
               'label="2. GET /v1/namespaces/db/tables/t\\n→ {metadata-location, properties}"];')
    dot.append('        s3a [shape=box, style=filled, fillcolor=lightgreen, '
               'label="3. GET s3://bucket/.../metadata.json\\n(direct to S3 — bypasses catalog!)"];')
    dot.append('        s4 [shape=box, style=filled, fillcolor=lightgreen, '
               'label="4. GET s3://bucket/.../manifest-list.avro\\n(direct to S3)"];')
    dot.append('        s5 [shape=box, style=filled, fillcolor=lightgreen, '
               'label="5. GET s3://bucket/.../manifest.avro\\n(direct to S3)"];')
    dot.append('        s6 [shape=box, style=filled, fillcolor=lightgreen, '
               'label="6. GET s3://bucket/.../data-0001.parquet\\n(direct to S3)"];')
    dot.append('        s1 -> s2 -> s3a -> s4 -> s5 -> s6;')
    dot.append('    }')

    dot.append('    engine -> s1 [style=invis];')
    dot.append('    engine -> catalog [label="  steps 1-2\\n  (tiny JSON)", color=blue];')
    dot.append('    engine -> s3 [label="  steps 3-6\\n  (heavy reads)", color=darkgreen, style=bold];')

    dot.append('}')
    return _render_dot("\n".join(dot), filename, output_dir)


def render_governance_vs_rest(
    filename: str = "governance_vs_rest",
    output_dir: str = ".",
) -> str:
    """Render governance catalog vs REST catalog concerns."""
    dot = ['digraph GovVsRest {']
    dot.append('    rankdir=TB;')
    dot.append('    node [fontname="Courier", fontsize=9];')
    dot.append('    labelloc="t"; label="Governance Catalog vs REST Catalog"; '
               'fontsize=13; fontname="Helvetica Bold";')

    # Governance
    dot.append('    subgraph cluster_gov {')
    dot.append('        label="Governance Catalog"; style=rounded; color=purple; fontsize=11;')
    dot.append('        gov [shape=box, style=filled, fillcolor="#E1BEE7", '
               'label="Unity / Gravitino / DataHub\\n──────────────────\\n'
               'Access control (RBAC/ABAC)\\n'
               'Data lineage tracking\\n'
               'Schema registry\\n'
               'Audit logging\\n'
               'Data quality rules\\n'
               'Discovery & search\\n'
               'Cross-engine metadata"];')
    dot.append('    }')

    # REST Catalog
    dot.append('    subgraph cluster_rest {')
    dot.append('        label="Iceberg REST Catalog"; style=rounded; color=blue; fontsize=11;')
    dot.append('        rest [shape=box, style=filled, fillcolor=lightblue, '
               'label="Polaris / Tabular / Nessie\\n──────────────────\\n'
               'Table location resolution\\n'
               'Commit coordination (CAS)\\n'
               'Credential vending\\n'
               'Namespace management\\n'
               'Snapshot tracking"];')
    dot.append('    }')

    # Relationship
    dot.append('    gov -> rest [label="  governance catalog\\n  MAY delegate table ops\\n  '
               'to REST catalog", style=dashed, color=gray];')
    dot.append('    rest -> gov [label="  REST catalog\\n  MAY report to\\n  governance catalog", '
               'style=dashed, color=gray];')

    dot.append('    note [shape=plaintext, label='
               '"Governance = WHO can access WHAT and WHY\\n'
               'REST Catalog = WHERE is the table and HOW to commit\\n'
               '\\n'
               'They solve different problems.\\n'
               'A governance catalog often wraps a REST catalog."];')

    dot.append('}')
    return _render_dot("\n".join(dot), filename, output_dir)


def render_vendor_catalogs(
    filename: str = "vendor_catalogs",
    output_dir: str = ".",
) -> str:
    """Render vendor-specific catalog landscape."""
    dot = ['digraph VendorCatalogs {']
    dot.append('    rankdir=TB;')
    dot.append('    node [fontname="Courier", fontsize=9];')
    dot.append('    labelloc="t"; label="Vendor Catalog Landscape"; '
               'fontsize=13; fontname="Helvetica Bold";')

    dot.append('    irc [shape=box, style="filled,bold", fillcolor=lightyellow, '
               'label="Iceberg REST Catalog Spec\\n(open standard)\\n──────────────────\\n'
               'Tables, Namespaces,\\nCommits, Views"];')

    vendors = [
        ("Polaris\\n(Snowflake)", "#90CAF9",
         "Open source (IRC-based)\\nRBAC, credential vending\\n"
         "Snowflake-native integration"),
        ("Unity Catalog\\n(Databricks)", "#A5D6A7",
         "Tables + ML models + volumes\\n+ functions + connections\\n"
         "Broader object types"),
        ("AWS Glue", "#FFCC80",
         "AWS-native, serverless\\nTight S3/Athena/EMR integration\\n"
         "Glue-specific API + IRC support"),
        ("Nessie\\n(Dremio)", "#CE93D8",
         "Git-like branching for tables\\nMulti-table transactions\\n"
         "IRC-compatible"),
        ("Gravitino\\n(Apache)", "#EF9A9A",
         "Meta-catalog: wraps multiple\\ncatalogs (Hive, Iceberg, etc.)\\n"
         "Governance + federation"),
    ]

    for i, (name, color, desc) in enumerate(vendors):
        dot.append(f'    v{i} [shape=box, style=filled, fillcolor="{color}", '
                   f'label="{name}\\n──────────\\n{desc}"];')
        dot.append(f'    irc -> v{i} [label="  implements/extends"];')

    dot.append('}')
    return _render_dot("\n".join(dot), filename, output_dir)


def render_file_sharing_model(
    filename: str = "file_sharing",
    output_dir: str = ".",
) -> str:
    """Render the file-sharing model that forces open standards."""
    dot = ['digraph FileSharing {']
    dot.append('    rankdir=TB;')
    dot.append('    node [fontname="Courier", fontsize=9];')
    dot.append('    labelloc="t"; label="File-Sharing Model: Why Open Standards Win"; '
               'fontsize=13; fontname="Helvetica Bold";')

    # Producers
    dot.append('    subgraph cluster_produce {')
    dot.append('        label="Data Producers"; style=rounded; color=blue;')
    dot.append('        p1 [shape=box, style=filled, fillcolor=lightblue, label="Spark"];')
    dot.append('        p2 [shape=box, style=filled, fillcolor=lightblue, label="Flink"];')
    dot.append('        p3 [shape=box, style=filled, fillcolor=lightblue, label="dbt"];')
    dot.append('    }')

    # REST Catalog
    dot.append('    catalog [shape=box, style="filled,rounded", fillcolor=lightyellow, '
               'label="REST Catalog\\n(any IRC impl)\\n──────────\\n'
               'Resolves: table → metadata location\\n'
               'Coordinates: commits (CAS)\\n'
               'Vends: S3 credentials"];')

    # Object Store
    dot.append('    s3 [shape=folder, style=filled, fillcolor=gray90, '
               'label="Object Store (S3/GCS)\\n──────────────────\\n'
               'metadata.json\\nmanifest-list.avro\\nmanifest.avro\\n*.parquet\\n'
               '\\nOPEN FORMATS\\nAny engine can read"];')

    # Consumers
    dot.append('    subgraph cluster_consume {')
    dot.append('        label="Data Consumers"; style=rounded; color=darkgreen;')
    dot.append('        c1 [shape=box, style=filled, fillcolor=lightgreen, label="Trino"];')
    dot.append('        c2 [shape=box, style=filled, fillcolor=lightgreen, label="Snowflake"];')
    dot.append('        c3 [shape=box, style=filled, fillcolor=lightgreen, label="DuckDB"];')
    dot.append('        c4 [shape=box, style=filled, fillcolor=lightgreen, label="BigQuery"];')
    dot.append('    }')

    dot.append('    p1 -> catalog [label="  commit"];')
    dot.append('    p2 -> catalog [label="  commit"];')
    dot.append('    p3 -> catalog [label="  commit"];')
    dot.append('    catalog -> s3 [label="  metadata\\n  location"];')
    dot.append('    s3 -> c1 [label="  read"];')
    dot.append('    s3 -> c2 [label="  read"];')
    dot.append('    s3 -> c3 [label="  read"];')
    dot.append('    s3 -> c4 [label="  read"];')

    dot.append('    note [shape=plaintext, label='
               '"The FILES are the contract, not the catalog.\\n'
               'Any engine that reads Parquet + Iceberg metadata\\n'
               'can consume the data. No vendor lock-in.\\n'
               '\\n'
               'REST catalog is just the thin coordination layer."];')

    dot.append('}')
    return _render_dot("\n".join(dot), filename, output_dir)

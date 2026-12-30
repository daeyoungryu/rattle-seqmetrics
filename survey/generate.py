"""Rebuild the November 2026 PyPI screen with Python 3.10+ and the standard library."""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path
from urllib.request import urlopen

REV = "59933253cae12571f75535600e0cbfe39f02562b"
URL = f"https://raw.githubusercontent.com/hugovk/top-pypi-packages/{REV}/top-pypi-packages-30-days.min.json"
DIGEST = "d502e930718526669932733ad284d921e2bcd6b315148c810382a9d20113c9e0"
OUT = Path(__file__).with_name("top300.csv")

# Manual classifications by project name. Changing the snapshot requires a fresh review.
GROUPS = {
    "excluded": (
        "Outside the scope of this performance survey.",
        """
        certifi cryptography pyjwt pyasn1 truststore google-auth pyasn1-modules
        defusedxml requests-oauthlib oauthlib itsdangerous rsa pyopenssl msal bcrypt
        google-crc32c pynacl keyring xxhash authlib secretstorage joserfc azure-identity
        asn1crypto msal-extensions google-auth-httplib2 grpc-google-iam-v1 google-auth-oauthlib
        paramiko
        """,
    ),
    "native": (
        "Compare against existing compiled paths before proposing a standalone worker.",
        """
        charset-normalizer pyyaml cffi pydantic pydantic-core numpy markupsafe protobuf
        pandas pillow rpds-py multidict yarl aiohttp propcache frozenlist ruff lxml
        jiter scipy pyarrow greenlet regex psutil watchfiles grpcio uvloop httptools
        hf-xet msgpack psycopg2-binary tiktoken orjson tokenizers psycopg-binary scikit-learn
        uv matplotlib mypy zstandard kiwisolver pymupdf contourpy onnxruntime asyncpg
        rapidfuzz pypdfium2 brotli pyzmq
        """,
    ),
    "io": (
        "Network, storage or process latency may dominate. Isolate CPU work on local data first.",
        """
        boto3 urllib3 requests botocore httpx httpcore s3transfer starlette uvicorn
        filelock fsspec aiobotocore fastapi websockets aiohappyeyeballs httpx2 httpcore2
        openai sse-starlette google-api-core mcp dnspython huggingface-hub werkzeug redis
        s3fs psycopg execnet requests-toolbelt anthropic httpx-sse azure-core flask
        google-cloud-core websocket-client google-genai google-cloud-storage
        google-cloud-bigquery google-resumable-media docker jeepney ptyprocess playwright
        aiofiles pexpect google-api-python-client httplib2 gunicorn tornado watchdog
        azure-storage-blob snowflake-connector-python litellm cachecontrol
        """,
    ),
    "support": (
        "Types, compatibility helpers or bundled data offer little repeated computation by themselves.",
        """
        typing-extensions typing-inspection annotated-types six attrs tzdata platformdirs
        jsonschema-specifications annotated-doc googleapis-common-protos pytz trove-classifiers
        grpcio-status opentelemetry-semantic-conventions distro shellingham mypy-extensions
        opentelemetry-proto exceptiongroup tzlocal jaraco-classes mcp-types webencodings deprecated
        """,
    ),
    "tools": (
        "Measure an isolated operation separately from tooling startup, discovery and file access.",
        """
        pytest setuptools pip hatchling zipp importlib-metadata wheel coverage editables
        pytest-asyncio pytest-cov virtualenv alembic distlib pytest-xdist python-discovery
        nodeenv identify pre-commit grpcio-tools gitpython gitdb pytest-timeout pytest-json-ctrf
        griffelib ipython jedi black
        """,
    ),
    "runtime": (
        "Python callbacks, object state or scheduling are integral to typical calls.",
        """
        pluggy anyio opentelemetry-api sniffio aiosignal tqdm wrapt sqlalchemy tenacity
        opentelemetry-sdk typer proto-plus opentelemetry-exporter-otlp-proto-common
        opentelemetry-exporter-otlp-proto-http cloudpickle threadpoolctl joblib
        prompt-toolkit opentelemetry-instrumentation cycler blinker prometheus-client
        librt jaraco-functools asgiref dill decorator jaraco-context sentry-sdk traitlets
        backoff opentelemetry-util-http smmap opentelemetry-exporter-otlp-common structlog
        executing opentelemetry-exporter-otlp-proto-grpc opentelemetry-exporter-http-transport
        async-timeout matplotlib-inline pure-eval stack-data beartype aioitertools pyee
        python-json-logger
        """,
    ),
    "parsing": (
        "A port needs fixtures for grammar, error behavior and Python object construction.",
        """
        idna pycparser pygments h11 iniconfig python-dotenv jinja2 jsonschema referencing
        pathspec jmespath markdown-it-py tomlkit mdurl python-multipart pydantic-settings
        pyparsing et-xmlfile soupsieve beautifulsoup4 docstring-parser tomli mako pypdf
        email-validator hpack h2 hyperframe ruamel-yaml jsonpointer chardet flatbuffers
        cfgv python-docx toml docutils uritemplate jsonpatch python-pptx fastjsonschema
        markdown tinycss2 parso xmltodict asttokens ast-serialize
        """,
    ),
    "layout": (
        "Rendering behavior and locale or font conventions require a separate compatibility study.",
        "rich colorama fonttools babel reportlab",
    ),
    "specialized": (
        "Choose a specific operation and reference backend before comparing numerical or model work.",
        "sympy mpmath narwhals langchain-core langchain transformers",
    ),
}

# Decision, task, proposed scope or obstacle, upstream reference.
FOCUS = {
    "networkx": (
        "benchmark",
        "triangles",
        "Count triangles on simple undirected graphs with integer IDs. Check against NetworkX per-node counts.",
        "https://networkx.org/documentation/stable/_modules/networkx/algorithms/cluster.html#triangles",
    ),
    "more-itertools": (
        "benchmark",
        "consecutive_groups",
        "Group adjacent integers in input order. Preserve duplicates and breaks. Exclude custom ordering functions.",
        "https://more-itertools.readthedocs.io/en/stable/_modules/more_itertools/more.html",
    ),
    "openpyxl": (
        "benchmark",
        "coordinate_to_tuple",
        "Convert batches of plain uppercase A1 cells to one-based row and column pairs. Include repeat-heavy inputs.",
        "https://openpyxl.readthedocs.io/en/stable/_modules/openpyxl/utils/cell.html",
    ),
    "isodate": (
        "benchmark",
        "parse_date",
        "Parse strict YYYY-MM-DD dates. Include leap years and measure conversion to the same output type.",
        "https://raw.githubusercontent.com/gweis/isodate/master/src/isodate/isodates.py",
    ),
    "xlsxwriter": (
        "benchmark",
        "xl_rowcol_to_cell",
        "Format zero-based integer row and column pairs as relative A1 addresses in batches.",
        "https://xlsxwriter.readthedocs.io/utility.html",
    ),
    "packaging": (
        "review",
        "Version.release",
        "Extract numeric components of canonical dotted releases. Full PEP 440 normalization is a different task.",
        "https://packaging.pypa.io/en/stable/version.html",
    ),
    "python-dateutil": (
        "review",
        "isoparse",
        "A fixed ISO date path overlaps isodate. Date-time, offset and alternate date forms expand the scope.",
        "https://dateutil.readthedocs.io/en/stable/parser.html",
    ),
    "click": (
        "review",
        "wrap_text",
        "Investigate repeated paragraph wrapping. Indentation, whitespace and paragraph rules complicate parity.",
        "https://click.palletsprojects.com/en/stable/api/",
    ),
    "wcwidth": (
        "review",
        "wcswidth",
        "Measure terminal cell counts with the Unicode version pinned. Include combining marks and emoji.",
        "https://wcwidth.readthedocs.io/en/latest/api.html",
    ),
    "cachetools": (
        "review",
        "LRUCache",
        "Replay an integer key trace with fixed capacity. Per-call process overhead makes live cache access unsuitable.",
        "https://cachetools.readthedocs.io/en/latest/",
    ),
    "sortedcontainers": (
        "review",
        "SortedList",
        "Replay integer inserts and rank queries. Repeated calls on mutable Python objects need an in-process design.",
        "https://grantjenks.com/docs/sortedcontainers/sortedlist.html",
    ),
    "tabulate": (
        "review",
        "column widths",
        "Check repeated column measurements against the installed width backend. Formatting and alignment add work.",
        "https://github.com/astanin/python-tabulate",
    ),
    "sqlparse": (
        "review",
        "split",
        "Statement splitting needs dialect-aware fixtures for quotes, comments and embedded delimiters.",
        "https://sqlparse.readthedocs.io/en/stable/api.html",
    ),
}


def assessments():
    result = {}
    for category, (reason, projects) in GROUPS.items():
        for project in projects.split():
            if project in result or project in FOCUS:
                raise ValueError(f"Duplicate assessment for {project}")
            result[project] = (
                "exclude" if category == "excluded" else "defer",
                category,
                reason,
                "",
            )
    return result | FOCUS


def render(snapshot):
    if hashlib.sha256(snapshot).hexdigest() != DIGEST:
        raise ValueError(
            "Unexpected snapshot. Verify the pinned source before reclassifying."
        )
    projects = json.loads(snapshot)["rows"][:300]
    reviews = assessments()
    names = {row["project"] for row in projects}
    if len(names) != 300 or names != reviews.keys():
        raise ValueError(
            f"Missing {names - reviews.keys()}, extra {reviews.keys() - names}"
        )
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(
        [
            "rank",
            "project",
            "downloads_2026_11",
            "decision",
            "category_or_task",
            "rationale",
            "reference",
        ]
    )
    for rank, row in enumerate(projects, 1):
        project = row["project"]
        decision, category, reason, ref = reviews[project]
        writer.writerow(
            [
                rank,
                project,
                row["download_count"],
                decision,
                category,
                reason,
                ref or f"https://pypi.org/project/{project}/",
            ]
        )
    return out.getvalue().encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, help="Local copy of the pinned JSON")
    parser.add_argument(
        "--check", action="store_true", help="Verify the committed CSV without writing"
    )
    args = parser.parse_args()
    if args.snapshot:
        data = args.snapshot.read_bytes()
    else:
        with urlopen(URL, timeout=30) as response:
            data = response.read()
    csv_data = render(data)
    if args.check:
        if OUT.read_bytes() != csv_data:
            raise SystemExit("The CSV differs from the pinned survey")
    else:
        OUT.write_bytes(csv_data)
    print(dict(Counter(row[0] for row in assessments().values())))


if __name__ == "__main__":
    main()

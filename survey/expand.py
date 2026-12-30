"""Rebuild the 1,500-project November 2026 screen from the same source as generate.py."""

import argparse
import csv
import io
import json
from collections import Counter
from pathlib import Path
from urllib.request import urlopen

if __package__:
    from . import generate
else:
    import generate

LIMIT = 1500

# Manual project groups in snapshot order. Assign one main reason to defer or exclude.
GROUPS = {
    "native": (
        "Check the installed native library, accelerator or binary dependency "
        "before estimating a Python bottleneck.",
        """
        duckdb safetensors fastuuid uuid-utils lz4 cbor2 pymupdf-layout numba llvmlite
        polars opencv-python-headless ruamel-yaml-clib polars-runtime-32 ormsgpack
        backports-zstd av simplejson ijson tree-sitter triton zopfli nvidia-nccl-cu13
        msgspec hiredis rignore h5py cuda-bindings soundfile pillow-heif fastar
        opencv-python fastavro nodejs-wheel-binaries pyroaring lupa nvidia-cudnn-cu13
        imageio-ffmpeg nvidia-cublas sentencepiece cramjam ujson nvidia-cufft
        nvidia-cusolver nvidia-nvjitlink nvidia-cusparse nvidia-cuda-nvrtc
        nvidia-nvshmem-cu13 ctranslate2 nvidia-cuda-runtime cuda-toolkit
        nvidia-cuda-cupti google-re2 pyproj nvidia-cusparselt-cu13 nvidia-cufile
        python-magic srsly nvidia-nccl-cu12 nvidia-nvtx blis cymem preshed dbt-extractor
        pybase64 cchardet levenshtein pywin32 cairocffi nvidia-cudnn-cu12
        tree-sitter-javascript nvidia-cublas-cu12 pyclipper bitarray nvidia-ml-py
        nvidia-cuda-nvrtc-cu12 python-levenshtein tree-sitter-typescript
        nvidia-cufft-cu12 nvidia-cusparse-cu12 nvidia-cusolver-cu12 cachebox
        tree-sitter-python nvidia-nvjitlink-cu12 nvidia-cuda-cccl nvidia-curand-cu12
        pikepdf nvidia-cuda-runtime-cu12 nvidia-cuda-cupti-cu12 soxr numexpr h3
        nvidia-curand pyogrio jaxlib jpype1 nvidia-nvtx-cu12 faiss-cpu resvg-py
        nvidia-cusparselt-cu12 tree-sitter-bash rtree pglast inflate64 python-calamine
        py7zr pyppmd pybcj jellyfish python-snappy deltalake opencv-contrib-python
        jsonschema-rs tree-sitter-c protobuf-py-ext fastparquet cytoolz thefuzz whenever
        bottleneck z3-solver arro3-core tree-sitter-rust nemo-relay py-rust-stemmers
        libclang tree-sitter-java openai-harmony nvidia-cufile-cu12 tree-sitter-go
        numcodecs tree-sitter-c-sharp pyopengl apache-tvm-ffi highspy rasterio
        """,
    ),
    "io": (
        "Separate network, database, device, filesystem or process latency from "
        "any local computation.",
        """
        langsmith pyperclip slack-sdk jupyter-client py-key-value-aio databricks-sdk
        google-cloud-aiplatform awswrangler multiprocess pymysql caio kubernetes aiofile
        aiosqlite pymongo requests-file psycopg-pool py4j psycopg2 smart-open
        langgraph-sdk langgraph-checkpoint redshift-connector kombu pg8000 amqp datadog
        msrest stripe imageio grpclib posthog google-cloud-resource-manager modal
        portalocker langchain-openai temporalio confluent-kafka thrift pysocks nexus-rpc
        pygithub google-cloud-pubsub claude-agent-sdk pymssql databricks-sql-connector
        send2trash jupyter-server google-cloud-firestore elasticsearch opensearch-py
        postgrest realtime storage3 google-cloud-appengine-logging supabase curl-cffi
        terminado tifffile langchain-google-vertexai google-cloud-logging
        clickhouse-connect jupyter-server-terminals aioboto3 gspread zeep partd
        supabase-functions jupyterlab-server pyodbc gcsfs awscrt simple-websocket
        python-socketio python-engineio cloudpathlib diskcache socksio
        langchain-anthropic trio-websocket mysql-connector-python twilio pyiceberg
        sendgrid python-http-client datadog-api-client yt-dlp snowflake-sqlalchemy
        elastic-transport gql maxminddb google-cloud-monitoring
        google-cloud-bigquery-storage universal-pathlib azure-storage-queue oracledb
        oss2 snowplow-tracker simple-salesforce pooch langchain-google-genai whitenoise
        azure-storage-file-datalake slack-bolt ghapi firebase-admin pycares kafka-python
        aiodns azure-servicebus pyserial jira qdrant-client youtube-transcript-api
        sagemaker yfinance trino ldap3 pyathena groq pandas-gbq readchar aiokafka
        sounddevice neo4j python-gitlab resend pyqwest django-storages pika a2a-sdk
        pywebpush google-cloud-spanner tensorboard-data-server cdp-use
        langgraph-checkpoint-postgres google-cloud-storage-control mistralai paho-mqtt
        watchtower mysqlclient msrestazure django-redis sseclient-py granian
        google-cloud-tasks launchdarkly-eventsource lockfile obstore geventhttpclient
        langchain-google-community azure-cosmos kubernetes-asyncio ollama aiosmtplib pox
        geoip2 clickhouse-driver google-cloud-bigtable google-ads burner-redis
        google-cloud-speech azure-mgmt-resource scantree snowflake-snowpark-python
        launchdarkly-server-sdk azure-batch ffmpeg-python acryl-datahub line-bot-sdk
        multivolumefile minio elevenlabs aliyun-python-sdk-core google-cloud-run
        google-cloud-dataproc edge-tts primp cohere gremlinpython
        cloud-sql-python-connector httpx-ws langchain-aws adlfs firecrawl-anydoc
        office365-rest-python-client aiomysql azure-data-tables amplitude-analytics
        microsoft-kiota-http ifaddr e2b svix apprise gcloud-aio-storage
        google-cloud-vision azure-storage-file-share azure-ai-documentintelligence
        typesafe-sdk tritonclient azure-mgmt-compute motor livekit-api
        google-cloud-compute apache-airflow-providers-common-sql google-cloud-trace
        azure-mgmt-storage python-socks google-ai-generativelanguage fetch-use
        pickleshare msgraph-core connectrpc jaydebeapi azure-eventhub
        azure-monitor-query azure-datalake-store dagster-graphql smbprotocol livekit
        atlassian-python-api hypercorn google-cloud-translate chromadb
        google-generativeai fabric daytona-api-client daytona-api-client-async
        google-cloud-texttospeech waitress daytona-toolbox-api-client
        daytona-toolbox-api-client-async azure-ai-projects dagster-webserver nats-py
        autobahn aiormq aio-pika
        """,
    ),
    "support": (
        "First find a substantial repeated computation in this compatibility "
        "layer, type helper or data package.",
        """
        types-pyyaml types-requests deprecation typing-inspect types-protobuf
        langchain-protocol importlib-resources botocore-stubs pydantic-extra-types
        types-s3transfer types-toml boto3-stubs future types-certifi crashtest
        types-python-dateutil mypy-boto3-s3 genai-prices ml-dtypes pycountry entrypoints
        setproctitle azure-common backports-tarfile types-awscrt cuda-pathfinder
        agent-client-protocol google-cloud-audit-log holidays strenum notebook-shim
        overrides db-dtypes appdirs aenum shortuuid uc-micro-py dbt-common types-pytz
        azure-mgmt-core spacy-legacy grpcio-health-checking types-setuptools
        pandas-stubs emoji eval-type-backport types-jsonschema dbt-protos pyarrow-hotfix
        ua-parser-builtins py-cpuinfo langcodes bs4 python-utils pathlib-abc
        django-stubs-ext types-cffi types-pyopenssl types-urllib3 types-cachetools
        django-stubs mypy-boto3-sqs types-redis opentelemetry-semantic-conventions-ai
        incremental constantly python-ulid mypy-boto3-dynamodb dbt-semantic-interfaces
        lightning-utilities types-paramiko opensearch-protobufs audioop-lts
        openinference-semantic-conventions mypy-boto3-lambda types-aiobotocore-s3
        mypy-boto3-secretsmanager smdebug-rulesconfig types-aiobotocore monotonic
        types-boto3 uuid7 agent-detector mypy-boto3-sts contextlib2 ebcdic uuid6
        types-openpyxl mypy-boto3-ec2 coolname mypy-boto3-cloudformation datetime
        dagster-shared microsoft-kiota-abstractions sentinels etils types-deprecated
        mypy-boto3-rds livekit-protocol ag-ui-protocol atpublic types-croniter
        types-html5lib dotenv pytzdata aliyun-semantic-conventions types-psycopg2
        types-boto3-s3 types-psutil publication marshmallow-enum eth-utils
        djangorestframework-stubs pywin32-ctypes eth-typing bazel-runfiles
        types-aiofiles types-markdown pkgutil-resolve-name
        """,
    ),
    "tools": (
        "Profile an isolated operation apart from tooling setup, project "
        "discovery, builds or tests.",
        """
        pyproject-hooks build jupyter-core debugpy cython isort pytest-mock awscli
        setuptools-scm poetry-core vcs-versioning faker hypothesis invoke responses
        mccabe ipykernel nbclient nbconvert pycodestyle pyright installer dulwich moto
        ty pyflakes pkginfo pytest-rerunfailures fastapi-cli py fakeredis bytecode
        poetry grimp pip-api pip-audit testcontainers flake8 astroid freezegun
        import-linter pytest-split pylint fastapi-cloud-cli pytest-runner pbs-installer
        findpython respx jupyterlab notebook jupyter-lsp ninja selenium diff-cover
        pytest-django yamllint griffe factory-boy dbt-core papermill pytest-metadata
        weasel pytest-env time-machine jupyter-builder py-spy maturin basedpyright mock
        sphinx uv-build resolvelib cfn-lint pybind11 requests-mock vulture hatch-vcs
        ansible-core sphinxcontrib-jsmath datamodel-code-generator
        sphinxcontrib-serializinghtml mkdocs cmake sphinxcontrib-qthelp
        sphinxcontrib-devhelp ghp-import pbr sphinxcontrib-htmlhelp
        sphinxcontrib-applehelp tox flit-core mkdocs-get-deps deptry drf-spectacular
        pytest-html detect-installer mkdocs-material-extensions django-extensions
        swebench twine griffecli pip-tools poetry-plugin-export syrupy parameterized
        jupyter-console pytest-playwright pytest-randomly jupyter pytest-repeat ipdb
        vcrpy polyfactory meson prek pytest-httpx pyrefly pytest-benchmark dunamai
        pyinstaller-hooks-contrib pyproject-api pytest-socket locust sqlfluff
        pyinstaller harbor-rewardkit pydantic-evals aws-cdk-asset-awscli-v1 patchelf
        meson-python mongomock harbor c7n-org django-debug-toolbar scikit-build-core
        memray mutmut browser-harness pyinstrument pytest-base-url flower pytest-sugar
        ansible plumbum pytest-json-report radon cookiecutter autopep8 pytest-testmon
        mypy-protobuf poethepoet
        """,
    ),
    "excluded": (
        "Outside this survey of local text, numerical and data processing "
        "operations.",
        """
        pycryptodome argon2-cffi-bindings argon2-cffi bleach mmh3 scramp
        google-cloud-secret-manager pycryptodomex requests-aws4auth nh3 pyotp
        azure-keyvault-secrets ecdsa passlib cedarpy supabase-auth bandit python-jose
        oauth2client murmurhash semgrep lxml-html-clean hvac adal blake3
        azure-keyvault-keys msoffcrypto-tool id aws-requests-auth service-identity
        jwcrypto flask-login oscrypto asyncssh pyspnego google-cloud-kms py-vapid
        pydata-google-auth crcmod keyrings-google-artifactregistry-auth sshtunnel
        webauthn python-gnupg oletools pcodedmp http-ece dirhash zizmor detect-secrets
        pysftp gcloud-aio-auth workos microsoft-kiota-authentication-azure
        aliyun-python-sdk-kms pycrypto xmlsec azure-keyvault-certificates
        restrictedpython google-cloud-iam google-cloud-dlp pgpy pyzipper auth0-python
        standardwebhooks aws-msk-iam-sasl-signer-python djangorestframework-simplejwt
        eth-hash scp requests-ntlm python3-saml
        """,
    ),
    "runtime": (
        "Identify an operation independent of Python object identity, callbacks, "
        "framework state or scheduling.",
        """
        cyclopts pathable loguru opentelemetry-instrumentation-asgi nest-asyncio
        uncalled-for opentelemetry-instrumentation-fastapi fastmcp fastmcp-slim
        opentelemetry-instrumentation-requests comm opentelemetry-instrumentation-httpx
        toolz typeguard argcomplete opentelemetry-exporter-otlp langgraph click-plugins
        langgraph-prebuilt aiohttp-retry billiard celery click-repl vine
        click-didyoumean flask-cors django absl-py zope-interface colorlog orderly-set
        ddtrace synchronicity opentelemetry-instrumentation-threading pgvector
        apscheduler limits cleo lazy-loader async-lru nest-asyncio2 envier peewee
        coloredlogs opentelemetry-instrumentation-logging trio
        opentelemetry-instrumentation-sqlalchemy strands-agents stevedore logfire-api
        pydantic-ai-slim lazy-object-proxy opentelemetry-instrumentation-dbapi
        pydantic-graph cattrs dask graphene graphql-relay click-option-group
        jupyter-events opentelemetry-instrumentation-wsgi outcome locket langfuse
        opentelemetry-instrumentation-urllib3 bidict mlflow-skinny boltons
        djangorestframework pybreaker lazy-importer langchain-community
        opentelemetry-instrumentation-django sqlmodel dacite
        opentelemetry-instrumentation-psycopg2 glom retry face gevent
        opentelemetry-instrumentation-redis catalogue ddtrace-internal
        opentelemetry-instrumentation-aiohttp-client tblib zope-event dbt-adapters
        events opentelemetry-instrumentation-flask opentelemetry-instrumentation-urllib
        ordered-set mergedeep retrying slowapi docopt
        azure-monitor-opentelemetry-exporter mlflow confection spacy-loggers
        django-cors-headers cached-property fire configargparse pyrsistent fastcore
        openai-agents opentelemetry-exporter-prometheus wandb opentelemetry-distro
        mlflow-tracing cobble immutabledict opentelemetry-instrumentation-botocore
        logfire hydra-core huey opentelemetry-propagator-aws-xray aws-xray-sdk
        django-filter langchain-classic opentelemetry-instrumentation-grpc
        interface-meta typer-slim ray sqlalchemy-utils prometheus-fastapi-instrumentator
        databricks-labs-blueprint frozendict opentelemetry-resourcedetector-gcp paginate
        opentelemetry-resource-detector-azure tyro ratelimit
        azure-core-tracing-opentelemetry opencensus-context opencensus
        aws-lambda-powertools aiolimiter pydocket opentelemetry-instrumentation-asyncpg
        mini-swe-agent fasteners azure-monitor-opentelemetry grpc-interceptor twisted
        makefun opentelemetry-instrumentation-celery automat asgi-lifespan
        flask-sqlalchemy pathos aiohttp-cors ppft pyrate-limiter rq pyroscope-io
        opentelemetry-instrumentation-system-metrics openinference-instrumentation kfp
        asyncer uvicorn-worker google-adk argparse expiringdict dependency-injector
        dagster-pipes wtforms opentelemetry-instrumentation-psycopg dagster instructor
        dpath deepagents pydash django-timezone-field timeout-decorator bottle pypika
        red-black-tree-mod slicer prefect python-daemon json-rpc flask-wtf statsd
        opentelemetry-exporter-gcp-trace django-environ flexcache aliyun-trace priority
        jsii backcall constructs mando braintrust supervisor click-default-group
        browser-use opentelemetry-instrumentation-kafka-python django-celery-beat
        multitasking funcy mangum grpcio-reflection pebble
        """,
    ),
    "parsing": (
        "Define a representative format or transformation and fixtures for edge "
        "cases and error behavior.",
        """
        jsonschema-path nbformat sqlglot jsonref croniter lark marshmallow xlrd tomli-w
        pdfminer-six rfc3339-validator text-unidecode openapi-pydantic graphql-core
        python-slugify pytokens typedload pymupdf4llm mdit-py-plugins pdfplumber mistune
        wsproto arrow antlr4-python3-runtime linkify-it-py durationpy markdownify bracex
        cssselect2 wcmatch jsonpath-ng pandocfilters pendulum license-expression
        semantic-version phonenumbers py-serializable dataclasses-json packageurl-python
        cyclonedx-python-lib json-repair json5 filetype olefile isoduration fqdn
        pip-requirements-parser uri-template dateparser omegaconf inflection
        rfc3986-validator langchain-text-splitters tldextract tinyhtml5 libcst
        amazon-ion rfc3987-syntax snowballstemmer py-partiql-parser inflect unidiff
        strictyaml mashumaro html5lib ply unidecode openapi-schema-validator pytimeparse
        openapi-spec-validator requirements-parser pymdown-extensions jsonconversion
        validators parsedatetime cssselect markitdown schema ua-parser rfc3986 imagesize
        tld mammoth genson rdflib ftfy google-pasta pathvalidate courlan pyyaml-env-tag
        htmldate cron-descriptor parse trafilatura jsonpickle hyperlink python-hcl2
        rfc8785 cronsim feedparser pypdf2 justext dockerfile-parse backrefs pyrfc3339
        icalendar pyelftools jsonlines chevron avro pylatexenc uritools html2text ezdxf
        binaryornot jsonpath-python mutagen cloudevents simpleeval gast junitparser
        num2words iso8601 cel-python extract-msg python-frontmatter junit-xml
        user-agents feedparser-sgmllib rtfde netaddr pyxlsb roman-numerals puremagic
        giturlparse std-uritemplate dj-database-url python-crontab
        microsoft-kiota-serialization-json microsoft-kiota-serialization-text xlwt
        protobuf-py pyproject-metadata protobuf3-to-dict partial-json-parser
        microsoft-kiota-serialization-multipart microsoft-kiota-serialization-form
        flexparser pefile pamqp dbt-core-experimental-parser striprtf markdown2 astor
        elementpath pypng word2number astunparse aws-sam-translator cssutils
        parsimonious w3lib parse-type xmlschema configparser pyluach latex2mathml
        """,
    ),
    "layout": (
        "Match the relevant rendering, output formatting, layout or interactive "
        "environment.",
        """
        rich-rst ipython-pygments-lexers termcolor plotly jupyterlab-pygments textual
        humanize prettytable webcolors humanfriendly rich-toolkit pyphen weasyprint
        pydyf altair graphviz widgetsnbextension jupyterlab-widgets ipywidgets fpdf2
        seaborn questionary wasabi leather streamlit ansicolors pydeck pydot texttable
        alabaster cairosvg tensorboard progressbar2 mkdocs-material readme-renderer
        rich-argparse rich-click segno inquirerpy colorclass easygui blessed colorful
        python-bidi kaleido dash
        """,
    ),
    "specialized": (
        "Choose representative domain data, backend and output tolerances before "
        "timing a specific operation.",
        """
        shapely datasets deepdiff torch boolean-py pyspark statsmodels patsy
        scikit-image xgboost pytesseract einops accelerate spacy thinc magika
        delta-spark lightgbm agate swifter faster-whisper dask-expr
        sentence-transformers daff pdf2image opt-einsum great-expectations torchvision
        onnx skops formulaic pydub trimesh optuna geopandas jax pydeequ torchmetrics
        pywavelets xarray langdetect librosa altgraph pytorch-lightning timm keras
        pandera gepa tensorflow metricflow peft shap ortools pint fastembed catboost
        jsondiff
        """,
    ),
}


# Selection is a hypothesis. Timings and the tested API surface are recorded separately.
FOCUS = {
    "semver": (
        "benchmark",
        "numeric version precedence",
        "Compare valid major.minor.patch strings without prerelease tags or metadata.",
        "https://python-semver.readthedocs.io/en/latest/usage/compare-versions.html",
    ),
    "nltk": (
        "benchmark",
        "edit_distance",
        "Compare strings with unit costs and no transpositions.",
        "https://www.nltk.org/api/nltk.metrics.distance.html",
    ),
    "qrcode": (
        "benchmark",
        "util.lost_point",
        "Score precomputed binary QR matrices. Pin the library version and include input conversion.",
        "https://github.com/lincolnloop/python-qrcode/blob/main/qrcode/util.py",
    ),
    "natsort": (
        "benchmark",
        "natural order",
        "Sort ASCII strings with embedded unsigned decimal runs. Check equal keys and leading zeros.",
        "https://natsort.readthedocs.io/en/stable/api.html",
    ),
    "toposort": (
        "benchmark",
        "toposort",
        "Materialize dependency layers on integer graphs. Check deep and wide cases separately.",
        "https://pypi.org/project/toposort/",
    ),
    "geopy": (
        "benchmark",
        "great_circle",
        "Compare spherical distances on valid coordinate pairs with the same radius.",
        "https://geopy.readthedocs.io/en/stable/#geopy.distance.great_circle",
    ),
    "rank-bm25": (
        "benchmark",
        "BM25Okapi.get_scores",
        "Score queries against a fixed index. Distinguish indexing cost from repeated scoring.",
        "https://github.com/dorianbrown/rank_bm25",
    ),
    "python-stdnum": (
        "benchmark",
        "luhn.is_valid",
        "Check synthetic decimal strings in batches. Include valid and invalid check digits.",
        "https://github.com/arthurdejong/python-stdnum/blob/master/stdnum/luhn.py",
    ),
    "pfzy": (
        "review",
        "fuzzy_match",
        "Specify tie ordering and matched character positions, including asynchronous result handling.",
        "https://pypi.org/project/pfzy/",
    ),
    "geographiclib": (
        "review",
        "Geodesic.Inverse",
        "Ellipsoidal distances need reference tolerances near the poles and antipodal points.",
        "https://geographiclib.sourceforge.io/html/python/code.html",
    ),
    "compressed-rtf": (
        "review",
        "decompress",
        "Define limits on expanded data and expected behavior for incomplete streams.",
        "https://pypi.org/project/compressed-rtf/",
    ),
    "fuzzywuzzy": (
        "review",
        "fuzz.ratio",
        "Pin the matching backend and check rounding and tie behavior before comparing scores.",
        "https://pypi.org/project/fuzzywuzzy/",
    ),
    "korean-lunar-calendar": (
        "review",
        "setSolarDate",
        "Verify calendar data provenance, leap months, historical gaps and valid date bounds.",
        "https://pypi.org/project/korean-lunar-calendar/",
    ),
}


def assessments():
    result = FOCUS.copy()
    for category, (reason, projects) in GROUPS.items():
        decision = "exclude" if category == "excluded" else "defer"
        for name in projects.split():
            if name in result:
                raise ValueError(f"Repeated project in extension: {name}")
            result[name] = decision, category, reason, f"https://pypi.org/project/{name}/"
    return result


def render(snapshot):
    # The original generator verifies the pinned digest and the first 300 names.
    base = generate.render(snapshot)
    projects = json.loads(snapshot)["rows"][:LIMIT]
    extra = assessments()
    names = {row["project"] for row in projects}
    if len(names) != LIMIT or extra.keys() != {r["project"] for r in projects[300:]}:
        raise ValueError("Project groups do not cover ranks 301 to 1,500 exactly")
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    for rank, row in enumerate(projects[300:], 301):
        name = row["project"]
        writer.writerow([rank, name, row["download_count"], *extra[name]])
    return base + out.getvalue().encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, help="Pinned JSON for offline use")
    parser.add_argument("--output", type=Path, help="Write a new combined CSV at this path")
    args = parser.parse_args()
    if args.snapshot:
        snapshot = args.snapshot.read_bytes()
    else:
        with urlopen(generate.URL, timeout=30) as response:
            snapshot = response.read()
    blob = render(snapshot)
    if args.output:
        with args.output.open("xb") as f:
            f.write(blob)
    rows = list(csv.DictReader(io.StringIO(blob.decode("utf-8"))))
    for label, subset in [("301-1500", rows[300:]), ("1-1500", rows)]:
        print(label, dict(sorted(Counter(r["decision"] for r in subset).items())))


if __name__ == "__main__":
    main()

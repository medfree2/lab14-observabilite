#!/usr/bin/env bash
set -euo pipefail
JMETER_VERSION=5.6.3
JMETER_DIR="${RUNNER_TEMP:-/tmp}/apache-jmeter-${JMETER_VERSION}"
if [[ ! -x "$JMETER_DIR/bin/jmeter" ]]; then
 cd "${RUNNER_TEMP:-/tmp}"
 curl -fsSLO "https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-${JMETER_VERSION}.tgz"
 curl -fsSLO "https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-${JMETER_VERSION}.tgz.sha512"
 python3 - <<'CHECK'
from pathlib import Path
import hashlib,re
f=Path('apache-jmeter-5.6.3.tgz');expected=re.search(r'[a-fA-F0-9]{128}',Path(str(f)+'.sha512').read_text()).group().lower()
assert hashlib.sha512(f.read_bytes()).hexdigest()==expected,'Empreinte JMeter incorrecte'
CHECK
 tar xzf "apache-jmeter-${JMETER_VERSION}.tgz"
fi
printf '%s\n' "$JMETER_DIR/bin/jmeter"

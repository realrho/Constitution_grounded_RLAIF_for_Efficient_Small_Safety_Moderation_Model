# Connected-server dependency locks

`client.txt` and `serving.txt` preserve the installed package versions from the
verified source-H100 wheelhouse, SHA-256
`a3c736c5a7e8614b7d2ba17b5b3b60aaf009f1764f4da121af0c8fc57104fd40`.
The source record is [offline install verification](../../results/public/rrd-v8-development-resume-20261104/offline-install-result.json).
These small text files replace the need to transfer the wheelhouse to a connected
host; they do not change the measured environment or prove a new installation.

Torch-family packages preserve the recorded PyPI distribution versions, with
CUDA 12.8 runtime dependencies pinned separately. Setup checks the installed
Torch CUDA build, rather than assuming compatibility from the package version.
The spaCy model uses its original pinned GitHub wheel URL,
because that package is not installed from PyPI. Project build isolation uses
setuptools 80.9.0 and wheel 0.45.1 separately; runtime setuptools stays at the
recorded version. Setup checks installed versions and `pip check` independently
in both environments. Download/install reports record resolved artifacts; package
versions are pinned here, but index availability and host ABI compatibility still
need verification on the target Linux server.

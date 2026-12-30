# Release verification

A release contains a clean source archive and a Python wheel. Keep model weights, upstream samples, held-out material, run logs and individual predictions outside both files.

## Check the actual distribution

Extract the source archive into a new directory. Run the source check there before creating a virtual environment, installing the package or building any data. Use a separate Python 3.12 environment for the following commands.

```bash
python -B tools/check_distribution.py --source .
python -m pip install -r requirements/verification.txt
python -m pip wheel . --no-deps --no-build-isolation -w dist
python tools/check_distribution.py --wheel dist/*.whl
python tools/check_docs.py
python -m unittest discover -s tests
```

The source check examines every file in an extracted archive, including hidden files. In a Git checkout it examines tracked files. It verifies the reconstruction inventory, known rubric excerpts and reviewed media. The wheel check also verifies package data and license notices. These checks cannot establish the right to redistribute a file. Review the [source register](../../THIRD_PARTY_DATASETS.md) and [notices](../../NOTICE.md) separately.

## Verify the results

1. Install the wheel in an isolated environment and run the [demo](../../README.md) outside the source directory. The expected score is 50.00.
2. [Rebuild Public](../suite.md) from the pinned upstream sources. Compare the manifest fingerprint and units checksum with the published values. Record Python, Pillow and zlib versions for image comparisons.
3. Follow the [validation procedure](../validation.md) for score replay and the [website checks](../../website/README.md) for both languages. Verify the README figures and downloaded results against the same approved standings. Private results must contain only approved aggregates.
4. Record the release commit and SHA-256 checksums of the source archive and wheel. Report sensitive findings using [private reporting](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/configure-vulnerability-reporting/configure-for-a-repository).

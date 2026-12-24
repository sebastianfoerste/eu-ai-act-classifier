# GitHub Action

The repository holds a composite action, [`action.yml`](../action.yml), that runs the `--strict` gate of the CLI in a GitHub Actions job. It classifies one or more `SystemProfile` files and fails the step when a system is prohibited, when its classification requires review, or when a profile cannot be used.

## Use

```yaml
# .github/workflows/eu-ai-act-gate.yml
name: EU AI Act gate

on:
  pull_request:
    paths: ["ai-systems/**", ".github/workflows/eu-ai-act-gate.yml"]

permissions:
  contents: read

jobs:
  classify:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: sebastianfoerste/eu-ai-act-classifier@COMMIT_SHA
        with:
          version: "0.5.0"
          profiles: |
            ai-systems/spam-filter.json
            ai-systems/support-chatbot.json
```

Replace `COMMIT_SHA` with the full SHA of a commit on `main` that contains `action.yml`, or with a release tag that does. The tags up to `v0.5.0` do not contain it. A SHA cannot move; a tag can. The action is not listed on the GitHub Marketplace.

The reference and `version` are independent. The reference fixes the action. `version` fixes the rules: the action runs that release of [eu-ai-act-classifier](https://pypi.org/project/eu-ai-act-classifier/) from PyPI. uv installs its one dependency, Pydantic, in the newest compatible release. The example lists its own file under `paths`, so a pull request that changes only `version` runs the gate as well.

| Input | Required | Meaning |
|---|---|---|
| `profiles` | yes | Paths of the profiles, one per line, relative to the repository root. Patterns such as `*.json` are not expanded. |
| `version` | yes | One exact version, in quotes. There is no default, because a new release can classify the same profile differently: 0.4.0 fails `--strict` for profiles that 0.2.2 passed ([changelog](../CHANGELOG.md)). Ranges and wildcards are rejected. PyPI has no 0.3.0. |
| `artifact-name` | no | Name of the job artifact, `eu-ai-act-classification` by default. Names are unique within a workflow run, so give a second use of the action, or each leg of a matrix, its own. |

## Result

Every profile is classified, also after one has failed. The step then ends with the highest exit code:

| Exit code | Meaning |
|---|---|
| 0 | Every profile is `determined` and not prohibited. |
| 1 | At least one profile is `prohibited` or `requires_review`. |
| 2 | At least one profile cannot be read or is not a valid profile, or `version` or `profiles` cannot be used. |

- The job summary lists the outcome per profile, with the text report or the reason why there is none. GitHub shows at most 1 MiB per step; reports beyond that are left out, and the summary says so.
- The job artifact keeps the `--json` report of every classified profile.
- The step log has every report. Workflow commands are switched off while it prints them, so text in a profile cannot act on the job.

Everyone who can read the workflow run can read the summary, the log and the artifact. In a public repository, treat all three as public, and put no client data, personal data or confidential facts into a profile.

## What a pass means

A pass means that the classification is determined and not prohibited for the facts in the profile. It does not mean that the system complies with the AI Act:

- A system or a general-purpose AI model can pass with obligations open, also as minimal risk. The report lists them.
- A screen that the profile leaves out counts as its default. `{"name": "x"}` passes as minimal risk, because the facts that would put it in a higher tier default to none or false.
- The engine applies rules to the facts it is given and does not check them.

The action is not legal advice. A qualified human must review every result before reliance; see [what the classifier does and does not do](deterministic-classification-vs-legal-advice.md).

## Requirements

- The step uses the network to install uv, Python 3.13 if the runner has none, and the package from PyPI. The classification itself runs offline.
- The action reads only the profiles from the checkout. It does not use a virtual environment, a Python version file or a uv configuration that it finds there.
- `tests/test_github_action.py` runs the gate step on Linux, and `.github/workflows/action-smoke.yml` runs the whole action on an Ubuntu runner. macOS and Windows runners, container jobs and GitHub Enterprise Server are untested.
- The step runs in bash. Later steps of the job keep the uv they had, but setup-uv sets `UV_PYTHON_INSTALL_DIR` for them, so give the gate a job of its own if they use uv.

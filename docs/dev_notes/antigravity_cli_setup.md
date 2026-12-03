## Antigravity CLI (`agy`) Setup

### Running `agy`

To run `agy` CLI with Vertex AI billing for the project:
```bash
make agy-gcp

```

To run `agy` with the UA free tier:

```bash
agy

```

### Setting up `agy` locally

1. **Install the CLI**
* **macOS / Linux:**
```bash
curl -fsSL [https://antigravity.google/cli/install.sh](https://antigravity.google/cli/install.sh) | bash

```


*(Installs to `~/.local/bin/agy`. Make sure `~/.local/bin` is in your `PATH`, then open a new terminal.)*
* **Windows (PowerShell):**
```powershell
irm [https://antigravity.google/cli/install.ps1](https://antigravity.google/cli/install.ps1) | iex

```


* Verify the install:
```bash
agy --version

```




2. **Authenticate for Free Tier (`agy`)**
* Run `agy` in your terminal.
* Follow the browser OAuth prompt to sign in with your Google account.


3. **Authenticate for Vertex AI / GCP Billing (`make agy-gcp`)**
* Make sure the [Google Cloud CLI (`gcloud`)](https://cloud.google.com/sdk/docs/install) is installed and authenticated with Application Default Credentials (ADC):
```bash
gcloud auth application-default login

```


* Under the hood, `make agy-gcp` launches `agy` with `AGY_ADC_AUTH=true` (along with the project's `GOOGLE_CLOUD_QUOTA_PROJECT` / `GOOGLE_CLOUD_LOCATION` env vars) so requests route through Vertex AI billing instead of your personal account session.



### Useful Docs

* [Antigravity CLI — Getting Started](https://antigravity.google/docs/getting-started/)
* [Antigravity CLI — Install & Authentication (OAuth & ADC)](https://antigravity.google/docs/install/)
* [Antigravity — Enterprise & ADC Configuration](https://antigravity.google/docs/enterprise/)

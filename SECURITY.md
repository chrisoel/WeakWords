# Security

## Supported versions

Security fixes are provided for the latest version only. The programs contain
their libraries built in; a vulnerability in PDFium or qpdf is only fixed there
with a new release. Please always use the current version from the
[releases page](https://github.com/chrisoel/WeakWords/releases).

## Reporting a vulnerability

Please **do not open a public issue**. Report it privately via
**Security → Report a vulnerability** in this repository (GitHub private
vulnerability reporting). Helpful details are the affected version, the
operating system and – if possible – a sample file without confidential
content. You will usually get a first response within a week.

## Security model

- The tool works **entirely locally**: no network access, no telemetry.
  Documents never leave the computer.
- Input PDFs are treated as **untrusted**. They are processed by PDFium
  (reading) and qpdf (writing); updates of these libraries are applied promptly
  via Dependabot and a weekly pip-audit check.
- **Input limits** (default: 500 pages, 200 MB per PDF) prevent single files
  from exhausting the computer; larger files are skipped and reported.
- The **highlighted PDF is not sanitised**: it is a copy of the original with
  additional highlights. If the original contains JavaScript, embedded files or
  links, so does the copy.
- Encryption and permissions of the original are kept; if a document forbids
  comments, findings are only counted.
- Weak-word lists are read with `yaml.safe_load` and cannot execute code.
- The programs are not code-signed. Their authenticity can be verified with the
  `SHA256SUMS` file and GitHub's build provenance attestation:

  ```bash
  gh attestation verify WeakWords-windows.zip --repo chrisoel/WeakWords
  ```

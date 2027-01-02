# Disposable Email Domain List

This repository builds a slim, DNS-validated list of domains associated with
disposable email services.

The updater aggregates public disposable-domain feeds, normalizes messy source
formats, removes known legitimate mail providers from `allowlist.txt`, and keeps
domains that still have MX records, plus already listed domains whose status could
not be determined. Domains confirmed inactive by at least two independent DNS
operators are written to `cache/inactive_domains.txt` and skipped on future
runs.

## Download

Two versions are published from the same sources.

### Scanned list

Domains checked by DNS, without the ones confirmed inactive. Use it for most cases,
and match the exact domain of an address.

[TXT format](https://github.com/groundcat/disposable-email-domain-list/raw/master/domains.txt)

[JSON format](https://github.com/groundcat/disposable-email-domain-list/raw/master/domains.json)

### Unscanned list

All source domains without the DNS check. Use it when catching more domains matters
more than size. It is larger and includes inactive domains.

Subdomains are removed when a parent domain is listed, so match the domain of an
address and each of its parent domains: `bar.com` also covers `foo.bar.com`.

ICANN suffixes on the [Public Suffix List](https://publicsuffix.org/), such as `my.id`,
are left out, because matching them would block everyone who registers a name under
them. Listed domains under such a suffix are kept. Shared domains such as `ddns.net`
can be in the list when a source includes them, and then cover all their subdomains.

[TXT format](https://github.com/groundcat/disposable-email-domain-list/raw/master/domains_unscanned.txt)

[JSON format](https://github.com/groundcat/disposable-email-domain-list/raw/master/domains_unscanned.json)

## How It Works

1. Read source URLs from `config/sources.txt`.
2. Fetch JSON, plain text, conf-style, whitespace-delimited, or mixed-format domain lists.
3. Normalize domains, remove duplicates, and discard invalid entries.
4. Sort and deduplicate `allowlist.txt`, then exclude allowlisted legitimate providers.
5. Write the remaining domains, without ICANN public suffixes and subdomains of listed
   domains, to the unscanned list. If the Public Suffix List cannot be downloaded,
   the previous unscanned list is kept. The steps below apply to the scanned list only.
6. Skip domains already recorded in `cache/inactive_domains.txt`.
7. Query MX records across multiple public DNS resolvers.
8. Keep domains with any confirmed MX record.
9. Mark a domain inactive when no resolver returns an MX record and resolvers from
   at least two different operators answer NXDOMAIN or no MX. Timeouts and DNS
   errors do not count as evidence.
10. Treat every other domain as unknown: never cache it, keep it if it was already
   listed, and do not add it if it was not.
11. Cache inactive domains so future runs can skip them.

## Local Development

Always use a virtual environment for local Python commands:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -e .[dev]
```

Run tests:

```powershell
.\.venv\Scripts\python -m pytest
```

Update the generated lists:

```powershell
.\.venv\Scripts\update-disposable-domains --workers 64
```

## Automation

GitHub Actions runs the updater weekly on Mondays and can also be triggered
manually. If the generated output passes tests and sanity checks, the workflow
commits updates to:

- `allowlist.txt`
- `cache/inactive_domains.txt`
- `domains.txt`
- `domains.json`
- `domains_unscanned.txt`
- `domains_unscanned.json`

## Sources

The raw data is compiled from the active feeds in `config/sources.txt`. Sources
that are unavailable, access-blocked, or no longer maintained should be removed
from that file instead of being carried forward silently.

## Contribution

This repository does not accept direct contributions of new disposable domains;
it gathers and cleans public source lists. If a legitimate provider appears in
the output, add it to `allowlist.txt`.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).

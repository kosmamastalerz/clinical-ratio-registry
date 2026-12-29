# Clinical Statistical Consistency Registry (2016–2026)

Interactive DOI, PMCID, PMID, and journal lookup for 72,030 algorithmic mathematical discrepancies across 34,906 open-access clinical articles (scanned from 523,218 Europe PMC / PMC Open Access articles and 4,795,081 effect-size ratios), alongside the exposure-normalized 341-journal scorecard and an instant browser-based ratio checker.

- **Live Web Registry & Ratio Checker:** https://kosmamastalerz.github.io/clinical-ratio-registry/
- **Open-Source Python Engine:** [`code/ratio_checker.py`](code/ratio_checker.py) + 21 unit tests ([`code/test_ratio_checker.py`](code/test_ratio_checker.py))
- **Authors:** Kosma Mastalerz, Aleksander Zawlocki (2026)

## Automated Screening Notice

All entries in this registry were flagged by an automated deterministic algorithm across 523,218 JATS XML articles and have **not** been individually verified by hand (except for the 22 named examples verified in the preprint and the 278-case precision validation sample). A flagged numerical discrepancy does **not** prove that an article's scientific conclusions are invalid, nor does it imply misconduct. Readers, authors, and editors should always inspect the linked PubMed Central full text directly to confirm or rule out each flag.

## Open-Source Python Checker & Contributions

The complete 16-rule JATS XML parser and statistical consistency engine is public under the MIT License (`code/ratio_checker.py`). We encourage researchers, biostatisticians, and developers to inspect the rules, report edge cases, and open pull requests extending the script with additional deterministic checks and parameters.

```bash
pip install -r code/requirements.txt
python -m unittest discover -s code -p "test_*.py" -v
```

## License

Code is released under the MIT License (`LICENSE`). Derived registry data is released under CC-BY-4.0.

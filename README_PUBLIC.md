# IA_AHW_4 governance study: public materials
Code, data and coding sheets for "From Attestation to Accountability: An Empirical Evaluation of Medicare's New Clinical
AI Governance Incentive" (Parmenter and Weaver). Start with `ia_ahw_4_extraction/README.md`.

Licenses: code MIT (`LICENSE`); data and documentation CC BY 4.0 (`LICENSE-DATA.txt`).

## What is not included
The external framework documents and the text extracted from them are copyrighted by their publishers, so
`ia_ahw_4_extraction/frameworks/raw/` and `frameworks/text/` are omitted, as is the unpublished manuscript. The
curated quotes used in the analysis remain in `ia_ahw_4_extraction/data/` and `src/framework_seed.py`.

## Re-creating the framework files
From `ia_ahw_4_extraction/`: `python src/download_frameworks.py` fetches every file below except F07 and checks its
SHA-256. F07 (Duke ABCDS, Economou-Zavlanos et al., JAMIA 2024, doi 10.1093/jamia/ocad221) must be saved by hand from
https://pmc.ncbi.nlm.nih.gov/articles/PMC10873841/ as `frameworks/raw/F07_duke_jamia_pmc.pdf`. Then run
`python src/run_all.py --skip-download`. Publishers can change files after the pin date; a hash mismatch is reported,
not overwritten.

| ID | File name | Source URL | SHA-256 (pinned 2026-11-27) |
|---|---|---|---|
| F01 | F01_nist_ai_rmf_1_0.pdf | https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf | `7576edb531d9848825814ee88e28b1795d3a84b435b4b797d3670eafdc4a89f1` |
| F02 | F02_nist_playbook.pdf | https://airc.nist.gov/docs/AI_RMF_Playbook.pdf | `65d6101d806502875aadb0fd19a75c3a9cc9a5e9461129e9398a39192d8202d2` |
| F03 | F03_nist_ai_600_1.pdf | https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf | `6e73620ab6b64e90ef2c04bf0e0d6246185a2f4b1b13cab0df494496cff89b6a` |
| F04 | F04_jc_chai_ruaih.pdf | https://assets.ctfassets.net/7s4afyr9pmov/5RX4XUbRg0l1JG0gwXGkTM/bea3c1949d6d8cdd8ec2ae2f82f737ad/JC-CHAI_RUAIH_Guidance.pdf | `e825d0c11c07421bc910465a4af095931663c86bd76bbcaaf1920a808a5b4457` |
| F05 | F05_future_ai_bmj.pdf | https://media.tghn.org/medialibrary/2025/03/FUTURE-AI-_international_consensus_guideline_for_trustworthy_and_deployable_artificial_intelligence_in_healthcare.pdf | `1b5fcd2092ce7d495ea5da6dcb444cb7a19674ea80c769e28974372509bcb45a` |
| F07 | F07_duke_jamia_pmc.pdf | manual download (see below) | `06937040a6930267dabf1ceb527578258d6d4a352b49f777f45abde4027f6af3` |
| F08 | F08_chai_blueprint_v1.pdf | https://www.chai.org/api/pdf?url=//assets.ctfassets.net/7s4afyr9pmov/4AXIWGIlcrjWDaW2ueTaRS/f98e5cb2528187635895cce6ba5ec309/Blueprint_for_Trustworthy_AI.pdf | `fca0ef8e4faaf6f947859a2e99d37367123d2abc5c47d18b3de0d119a25606c7` |
| F09 | F09_chai_responsible_ai_guide.pdf | https://assets.ctfassets.net/7s4afyr9pmov/6e7PrdrsNTQ5FjZ4uyRjTW/c4070131c523d4e1db26105aa51f087d/CHAI_Responsible-AI-Guide.pdf | `ef6a384b312704b11e942a1f8dfa1b1e1c0da30ed9e761e566a56f183e0305ae` |
| F12 | F12_who_lmm_2024.pdf | https://iris.who.int/server/api/core/bitstreams/e9e62c65-6045-481e-bd04-20e206bc5039/content | `b85c025219cc483f1e05427290660f7c6cffc7830bf2e9f5af46e4045e011d41` |

Frameworks F03, F08, F09 and F12 were downloaded during screening but no controls were drawn from them; see
`data/framework_screening_log.csv`.

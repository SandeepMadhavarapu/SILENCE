# Phase 0 | Evidence and corrections
The following is a source audit, not a replication. No local data or experimental results.

|Claim|Source|Status|
|---|---|---|
|September 29, 2023 NYC storm. BayFlood used images and Bayesian inference and studied demographic differences in reports.|R1|Verified|
|High-risk tract population 1,046,493. Of those, 832,929 lacked sensors, 390,121 lacked flood 311 reports, 254,159 lacked predicted stormwater accumulation and 100,150 lacked all three indicators.|R1|Verified as overlapping tract populations. They are not individual confirmed victims.|
|Joint occurrence/reporting inference and multi-storm NYC analysis are new.|R2, R3|Corrected. Prior art exists.|
|Heat and hot water reporting bias was studied in NYC.|R3|Verified|
|Continuous-time omission detection exists.|R4|Verified|
|Adaptive conformal inference guarantees each storm's false alarm rate.|R5|Corrected. Long-run coverage is different.|
|Using other complaint categories to correct reporting bias is new.|R6|Corrected|
|400 sensors and over 2400 recorded events since October 2020.|D1|Verified at the July 22, 2026 announcement. These are not independent storm counts or current uptime.|
|Minute measurements and request route.|D2, D3|Verified. Access and completeness unverified.|
|Public deployment metadata and event summaries.|D5, D6|Verified. Continuous uptime unverified.|
|Daily 311 updates and intake channel where available.|D4, D8|Verified. Exact categories, publication delays and timestamp semantics unverified.|
|MRMS precipitation products exist.|D7|Verified. Historical sample coverage unverified.|
|Utility archives, redistribution rights, zero total cost and timeline.|None established|Unverified|
|Deficits prove communications failure or standard detectors always ignore zero counts.|None established|Withdrawn|
|Bayesian fitting alone identifies reporting probability.|See feasibility.md|Corrected by scaling argument|
|Advanced methods improve this task or earlier code passed tests.|No run here|Unverified|
|Portfolio and publication scores.|Subjective|Withdrawn|

## Three closest comparisons
1. R2 already pools NYC storms with spatial occurrence and reporting inference and evaluates future reports. Test against withheld physical measurements and compare fixed-budget rankings. A simplified reproduction would need clear labeling.
2. R1 already investigates reporting bias using risk-adjusted regressions following flood estimation. An equivalent joint dynamic observation likelihood was not verified. Test whether storm-specific proxies improve decisions beyond environmental prediction.
3. R3 models underlying heating problems and conditional reporting. Extend the evaluation to storm-specific point measurements and held-out weather episodes.

These are proposed extensions. Global novelty is unverified.

## References
- R1 Franchi et al. (2026), Nature Communications. [Improving flood detection with large-scale dashboard camera data](https://www.nature.com/articles/s41467-026-75938-1)
- R2 Agostini, Pierson and Garg (2024), AAAI. [A Bayesian Spatial Model to Correct Under-Reporting in Urban Crowdsourcing](https://ojs.aaai.org/index.php/AAAI/article/download/30190/32112) and [preprint](https://arxiv.org/html/2312.11754v1)
- R3 Boxer, Hong, Kontokosta and Neill (2025), Annals of Applied Statistics. [Estimating reporting bias in 311 complaint data](https://doi.org/10.1214/24-AOAS2003)
- R4 Liu and Hauskrecht (2021), ICML. [Event Outlier Detection in Continuous Time](https://proceedings.mlr.press/v139/liu21g.html)
- R5 Gibbs and Candes (2021), NeurIPS. [Adaptive Conformal Inference Under Distribution Shift](https://papers.neurips.cc/paper_files/paper/2021/hash/0d441de75945e5acbc865406fc9a2559-Abstract.html)
- R6 Gonzalez et al. (2019), Annals of the New York Academy of Sciences. [NYC Panel on Climate Change, chapter 2](https://doi.org/10.1111/nyas.14007)
- D1 [NYU deployment announcement](https://earthsystemsinstitute.nyu.edu/news/floodnet-nyc-reaches-400-sensors)
- D2 [FloodNet methodology](https://www.floodnet.nyc/methodology)
- D3 [FloodNet request instructions](https://www.floodnet.nyc/contact)
- D4 [NYC 311](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9)
- D5 [Deployment metadata](https://data.cityofnewyork.us/Environment/FloodNet-Sensor-Deployment-Metadata/kb2e-tjy3/about_data)
- D6 [Flood events](https://data.cityofnewyork.us/Environment/FloodNet-Street-Flooding-Events-Measured-by-FloodN/aq7i-eu5q)
- D7 [NOAA MRMS](https://inside.nssl.noaa.gov/mrms/)
- D8 [NYC311 channel documentation](https://www.nyc.gov/311/nyc311-enhances-service-request-open-dataset.page)

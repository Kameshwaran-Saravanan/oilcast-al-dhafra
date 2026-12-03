# What already exists, and how SheenWatch is different

*This is the "short note on anything that already exists" required for the 19 December submission. It is a draft: refine it as the project develops.*

## Existing solutions

**SkyTruth Cerulean** ([skytruth.org/cerulean](https://skytruth.org/Cerulean/))
A free, global system that runs a machine-learning model over every Sentinel-1 radar image of the ocean to flag possible oil slicks. It has a public map and an API, and it links slicks to nearby ships. It does not provide response services, does not forecast where a slick will drift, and does not alert specific local sites.

**EMSA CleanSeaNet** ([emsa.europa.eu](https://www.emsa.europa.eu/csn-menu.html))
The European Union's satellite oil-spill service. It sends alerts to coastal states roughly 20 to 30 minutes after an image is taken. It covers European waters only.

**UAE national monitoring**
The Ministry of Climate Change and Environment reported that the UAE's technical monitoring and environmental assessment system detected the October 2026 tanker spill off Umm Al Quwain.

**Research on the Gulf and the UAE**
- Deep learning (vision transformer) on Sentinel-1 for UAE waters: [ISPRS Annals, 2025](https://isprs-annals.copernicus.org/articles/X-G-2025/57/2025/)
- U-Net on Sentinel-1 plus Sentinel-2 in Gulf coastal waters; detection was much weaker near the coast than offshore: [Khalifa University](https://khazna.ku.ac.ae/en/publications/oil-spill-detection-and-mapping-using-sentinel-1-and-sentinel-2-i/)
- Sentinel-1 monitoring over the Gulf, aimed at linking detection to a drift model; found radio-interference artefacts: [UCLouvain master's thesis, 2023](https://thesis.dial.uclouvain.be/entities/masterthesis/ca2075ef-b8f0-4b24-a4fc-7f7f6b3a28f9)
- Radar plus optical detection in the northern Gulf: [KFUPM](https://pure.kfupm.edu.sa/en/publications/advancing-marine-oil-spill-detection-in-the-arabian-gulf-a-synerg/)

These studies focus on **detection accuracy**. None of them is an alert service for named local sites.

## How SheenWatch is different

We do not claim to be the first to detect oil from space. Our contribution is what happens **after** a detection, for **Al Dhafra specifically**:

1. **Specific sites.** It tells the people responsible for a named place (the Mirfa and Shuweihat intake areas, the Marawah reserve, Bu Tinah, the Mirfa mangroves) whether oil is heading their way.
2. **Time to arrival.** It forecasts the drift with wind and currents and gives an estimated arrival time and probability, not just a shape on a map.
3. **Confidence.** Each alert carries a confidence level (from the wind conditions and agreement with Cerulean), plus a Confirm / False alarm button so the system learns which alerts were real.
4. **Plain language, two languages.** Alerts are short messages in English and Arabic, not technical map files.
5. **Open and free to run.** It is built on free satellite data and open-source tools, so anyone can keep it running after the hackathon.
6. **Tested on a real event.** We test it on the real October 2026 spill.

SheenWatch is an open, local extra layer that sits alongside official monitoring. It does not replace it.

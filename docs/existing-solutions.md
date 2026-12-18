# What already exists, and how OilCast is different

*This is the "short note on anything that already exists" required for the 19 December submission. Updated 18 December 2026.*

## Existing solutions

**SkyTruth Cerulean** ([skytruth.org/cerulean](https://skytruth.org/cerulean/))
A free, global system that runs a machine-learning model over every Sentinel-1 radar image of the ocean to flag possible oil slicks. It has a public map and an API, and it links slicks to nearby ships. It does not provide response services, does not forecast where a slick will drift, and does not alert specific local sites.

**EMSA CleanSeaNet** ([emsa.europa.eu](https://www.emsa.europa.eu/csn-menu.html))
The European Union's satellite oil-spill service. It sends alerts to coastal states roughly 20 to 30 minutes after an image is taken. It covers European waters only.

**UAE national monitoring**
The Ministry of Climate Change and Environment reported that the UAE's technical monitoring and environmental assessment system detected the October 2026 tanker spill off Umm Al Quwain.

**Commercial detection services**
Several companies sell satellite oil-spill detection to governments and the oil and shipping industry, usually with alerts to the paying client. They are not free, and the results are not open.

## Existing drift models

- **OpenDrift / OpenOil** (Norwegian Meteorological Institute): open-source, used operationally in Norway. OilCast uses it; we did not build our own drift model.
- **NOAA GNOME**: free oil drift model from the US National Oceanic and Atmospheric Administration, used by its spill responders.
- **MEDSLIK-II**: open-source oil spill model, developed for the Mediterranean.
- **OILMAP** and similar commercial models: used by response companies and the oil industry.

These models need an expert to set up each run, with a slick outline, weather data and a run setup. On their own, they do not tell a named site whether oil is coming.

## Research on the Gulf and the UAE
- Deep learning (vision transformer) on Sentinel-1 for UAE waters: [ISPRS Annals, 2025](https://isprs-annals.copernicus.org/articles/X-G-2025/57/2025/)
- U-Net on Sentinel-1 plus Sentinel-2 in Gulf coastal waters; detection was much weaker near the coast than offshore: [Khalifa University](https://khazna.ku.ac.ae/en/publications/oil-spill-detection-and-mapping-using-sentinel-1-and-sentinel-2-i/)
- Sentinel-1 monitoring over the Gulf, aimed at linking detection to a drift model; found radio-interference artefacts: [UCLouvain master's thesis, 2023](https://thesis.dial.uclouvain.be/entities/masterthesis/ca2075ef-b8f0-4b24-a4fc-7f7f6b3a28f9)
- Radar plus optical detection in the northern Gulf: [KFUPM](https://pure.kfupm.edu.sa/en/publications/advancing-marine-oil-spill-detection-in-the-arabian-gulf-a-synerg/)

These studies focus on **detection accuracy**. None of them is an alert service for named local sites.

## How OilCast is different

Detection from radar and drift forecasting both already exist, and we use existing tools for both:
Sentinel-1 data, and the OpenDrift model. We do not claim to be the first to do either. Our contribution
is to connect them into **one free, open pipeline for Al Dhafra**, from detection to the people at a named site:

1. **Detection to drift to named sites, in one command.** A radar detection is drifted for 96 h. Then it is
   checked against named Al Dhafra areas, the Shuweihat and Mirfa coasts and the Marawah reserve, with a
   share of oil and a first arrival time for each. It also reports island shores outside those areas,
   such as Sir Bani Yas.
2. **An alert a site team can act on.** The alert is a short Telegram message in English and Arabic, not a map file. It has:
   - plain likelihood words (LIKELY, POSSIBLE, UNLIKELY);
   - what to do now;
   - who to contact, by role;
   - the next satellite check;
   - three reply buttons that record what people actually saw.
3. **Shaped by real users.** Version 3 of the alert came from two testers who work in UAE utility and
   oil and gas operations.
4. **Honest about confidence.** The alert says when the wind was too light for reliable radar, when
   nobody has confirmed the oil, and when a scene is too calm to judge, in which case it sends no alert.
5. **Free and open.** It uses free data and open-source code under the MIT licence. One caveat:
   Google Earth Engine is free only for non-commercial use. Operational use needs a commercial licence,
   or a move to the free Copernicus Data Space Ecosystem.

What we do **not** have, compared with mature services: a machine-learning detector, a check against SkyTruth Cerulean or
other sources, ship identification, testing on a real spill in Al Dhafra waters, and around-the-clock operation.

OilCast is an open, local extra layer that sits alongside official monitoring. It does not replace it.

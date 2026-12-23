// Tenerife Rural -> Urban Expansion (2017 -> 2025) using all 64 Satellite Embedding dimensions
var tenerife = ee.Geometry.Rectangle([-16.94, 27.99, -16.11, 28.60]);
var embCol = ee.ImageCollection('GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL').filterBounds(tenerife);
var emb2017 = embCol.filterDate('2017-01-01', '2018-01-01').mosaic().clip(tenerife);
var emb2021 = embCol.filterDate('2021-01-01', '2022-01-01').mosaic().clip(tenerife);
var emb2025 = embCol.filterDate('2025-01-01', '2026-01-01').mosaic().clip(tenerife);

// ESA WorldCover 2021 ground truth (50 = Built-up, 80 = Water)
var wc = ee.ImageCollection('ESA/WorldCover/v200').first().clip(tenerife);
var land = wc.neq(80);
var isUrban2021 = wc.eq(50).rename('urban').updateMask(land);

// Train fast Random Forest on 2021 64-d embeddings, apply to 2017 & 2025
var samples = emb2021.addBands(isUrban2021).stratifiedSample({
  numPoints: 400,
  classBand: 'urban',
  classValues: [0, 1],
  classPoints: [800, 400],
  region: tenerife,
  scale: 30,
  seed: 42
});
var clf = ee.Classifier.smileRandomForest(40, null, 1, 0.5, null, 42).setOutputMode('PROBABILITY');
var trained = clf.train(samples, 'urban', emb2021.bandNames());

var pUrban17 = emb2017.classify(trained).updateMask(land);
var pUrban25 = emb2025.classify(trained).updateMask(land);

// True 64-d cosine distance between 2017 and 2025 (filters out noise & wildfire scars)
var embChange = ee.Image(1).subtract(emb2017.multiply(emb2025).reduce(ee.Reducer.sum())).updateMask(land);

var existingUrban = pUrban17.gte(0.55).selfMask();
var ruralToUrban = pUrban17.lt(0.40).and(pUrban25.gte(0.60)).and(embChange.gt(0.10)).selfMask();

Map.setOptions('SATELLITE');
Map.setCenter(-16.5458, 28.0634, 13); // Starts zoomed on #1 hotspot: San Isidro / Granadilla
Map.addLayer(existingUrban, {palette: ['#59B8FA']}, 'Existing Urban (2017)', true, 0.45);
Map.addLayer(ruralToUrban, {palette: ['#FF1E6E']}, 'New Rural -> Urban (2017-2025)', true, 0.85);
Map.addLayer(embChange, {min: 0, max: 0.4, palette: ['000000', 'ffaa00', 'ffffff']}, 'All 64-D Change (incl. 2023 fire)', false);

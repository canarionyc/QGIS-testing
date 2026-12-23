<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.44.8-Solothurn" styleCategories="AllStyleCategories">
  <pipe>
    <rasterrenderer opacity="0.85" alphaBand="-1" band="1" type="paletted" nodataColor="">
      <rasterTransparency/>
      <colorPalette>
        <paletteEntry value="1" alpha="0" color="#000000" label="Rural / Non-urban (transparent)"/>
        <paletteEntry value="2" alpha="130" color="#59b8fa" label="Existing Urban (2017)"/>
        <paletteEntry value="3" alpha="235" color="#ff1e6e" label="New Rural -> Urban (2017-2025)"/>
      </colorPalette>
    </rasterrenderer>
    <brightnesscontrast brightness="0" contrast="0" gamma="1"/>
    <huesaturation colorizeOn="0" saturation="0" grayscaleMode="0"/>
    <rasterresampler maxOversampling="2"/>
  </pipe>
  <blendMode>0</blendMode>
</qgis>

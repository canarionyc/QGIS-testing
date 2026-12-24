<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.44.8-Solothurn" styleCategories="AllStyleCategories">
  <pipe>
    <rasterrenderer opacity="0.85" alphaBand="-1" band="1" type="singlebandpseudocolor" classificationMin="-15" classificationMax="15" nodataColor="">
      <rastershader>
        <colorrampshader colorRampType="INTERPOLATED" classificationMode="1" clip="0">
          <item alpha="240" value="-15" label="-15 (Dimmer / LED shielding)" color="#00c7ff"/>
          <item alpha="175" value="-3" label="-3" color="#1a6ed8"/>
          <item alpha="0" value="-0.6" label="Unchanged" color="#000000"/>
          <item alpha="0" value="0.6" label="Unchanged" color="#000000"/>
          <item alpha="200" value="3" label="+3 (Growth)" color="#ff8f0d"/>
          <item alpha="240" value="10" label="+10" color="#ff2966"/>
          <item alpha="255" value="18" label="+18+ nW/cm²/sr" color="#fff294"/>
        </colorrampshader>
      </rastershader>
    </rasterrenderer>
  </pipe>
</qgis>

set grass=%1

if not exist %USERPROFILE%\nc_spm_full_v2beta1 call %grass% --tmp-project XY --exec g.download.project url=https://grass.osgeo.org/sampledata/north_carolina/nc_spm_full_v2beta1.tar.gz path=%USERPROFILE%

set grass=%1

call %grass% --tmp-mapset %USERPROFILE%\nc_spm_full_v2beta1 --exec python .github\workflows\rreport_json_dump.py
call %grass% --tmp-mapset %USERPROFILE%\nc_spm_full_v2beta1 --exec python .github\workflows\rtexture_crash_matrix.py

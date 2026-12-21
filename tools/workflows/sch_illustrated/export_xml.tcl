# XMATIC reads only the staged copy. Run separately from the PST exporter.
load [file join $::env(CDSROOT) tools bin orDb_Dll_Tcl64.dll] DboTclWriteBasic
set session [DboTclHelper_sCreateSession]
set design [file normalize [lindex $argv 0]]
set xml [file normalize [lindex $argv 1]]
set state [XMATIC_DSN2XML $design $xml]
if { ![$state OK] || ![file exists $xml] } {exit 3}

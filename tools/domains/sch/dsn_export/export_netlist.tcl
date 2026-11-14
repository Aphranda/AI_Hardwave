# 用 Capture 数据库接口在无 GUI 情况下导出 Allegro 网表（pstxnet/pstxprt/pstchip）。
# 用法: tclsh export_netlist.tcl <design.dsn> <netlist_dir> <cfg_file>
# 退出码: 0 成功 / 2 参数或环境错误 / 3 打开设计失败 / 4 网表引擎失败
#
# 注意：一个 tclsh 进程只导出一次。多次调用 orExecutePst 会让 pst 引擎崩溃
# （0xC0000409），这是已验证的边界，由外层 run.py 每次新建进程规避。

if {[llength $argv] < 3} {
    puts "USAGE: export_netlist.tcl <design.dsn> <netlist_dir> <cfg_file>"
    exit 2
}
lassign $argv designPath netlistDir cfgFile

set cdsRoot $::env(CDSROOT)
if {![info exists cdsRoot] || $cdsRoot eq ""} {
    puts "ERROR: CDSROOT is not set"
    exit 2
}
set dbDll [file join $cdsRoot tools bin orDb_Dll_Tcl64.dll]
set pstDll [file join $cdsRoot tools bin orPstSwp64.dll]
foreach f [list $designPath $dbDll $pstDll] {
    if {![file exists $f]} {
        puts "ERROR: missing file: $f"
        exit 2
    }
}
file mkdir $netlistDir

if {[catch {load $dbDll DboTclWriteBasic} err]} {
    puts "ERROR: load DboTclWriteBasic failed: $err"
    exit 2
}
if {[catch {load $pstDll Orpstswp} err]} {
    puts "ERROR: load Orpstswp failed: $err"
    exit 2
}

set session [DboTclHelper_sCreateSession]
set status [DboState]
set lPath [DboTclHelper_sMakeCString $designPath]
if {[catch {set design [DboSession_GetDesignAndSchematics $session $lPath $status]} err]} {
    puts "ERROR: open design failed: $err"
    exit 3
}
if {$design eq "NULL"} {
    puts "ERROR: design is NULL: $designPath"
    exit 3
}

# 参数顺序（由 orPstSwp64.dll 导出）：session appName design netlistDir cfg
# suppressWarnings combineStr flatnetNamingOption R C L J backup partTypeLength
#
# partTypeLength 必须给 255（= 设计里 "Allegro Setup Part Type Length"），
# 否则默认 31 会把长网络名截断（ORCAP-36005），导致与 GUI 产物名称级不一致。
set rc 1
if {[catch {
    set rc [orExecutePst $session "Capture" $designPath $netlistDir $cfgFile \
        0 "PCB Footprint" 0 "R" "C" "L" "J" 1 255]
} err]} {
    puts "ERROR: orExecutePst raised: $err"
    exit 4
}
puts "OREXECUTEPST_RC=$rc"
if {$rc != 0} {
    exit 4
}

foreach name {pstxnet.dat pstxprt.dat pstchip.dat} {
    set f [file join $netlistDir $name]
    if {![file exists $f]} {
        puts "ERROR: missing output $name"
        exit 4
    }
    puts "OUT $name [file size $f]"
}
puts "EXPORT_OK"
exit 0

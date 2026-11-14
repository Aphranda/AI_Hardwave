# 导出层次端口的“端口名 ↔ 网络名”对照表（只读，不保存设计）。
# 输出 TSV：kind \t page \t owner \t port \t net \t aliases \t sheet
#   kind=blockport：父页上层次块的端口；owner=块位号；sheet=父页所属 schematic
#   kind=sheetport：子页上放置的端口；owner=（空）；sheet=该 schematic 名
# 用法：tclsh dump_ports.tcl <design.dsn> <out.tsv>
if {[llength $argv] < 2} { puts "USAGE: dump_ports.tcl <dsn> <out.tsv>"; exit 2 }
lassign $argv dsn outPath

set cdsRoot $::env(CDSROOT)
load [file join $cdsRoot tools bin orDb_Dll_Tcl64.dll] DboTclWriteBasic
set session [DboTclHelper_sCreateSession]
set status [DboState]
set design [DboSession_GetDesignAndSchematics $session \
    [DboTclHelper_sMakeCString $dsn] $status]
if {$design eq "NULL"} { puts "OPEN_FAIL"; exit 3 }

set out [open $outPath w]
set rows 0

proc netinfo {net} {
    set name ""
    set aliases ""
    if {$net ne "NULL"} {
        set c [DboTclHelper_sMakeCString]
        catch {$net ComputeNetName $c}
        set name [DboTclHelper_sGetConstCharPtr $c]
        set status [DboState]
        if {![catch {set ai [$net NewNetAliasesIter $status]} err]} {
            if {$ai ne "NULL"} {
                while {1} {
                    set ac [DboTclHelper_sMakeCString]
                    set st ""
                    if {[catch {set st [$ai NextAlias $ac]} e]} { break }
                    if {[catch {DboState_Failed $st} failed]} { break }
                    if {$failed} { break }
                    set av [DboTclHelper_sGetConstCharPtr $ac]
                    if {$av ne ""} { lappend aliases $av }
                }
                catch {delete_DboNetAliasesIter $ai}
            }
        }
    }
    return [list $name [join $aliases ","]]
}

proc emit {out kind page owner port net sheet} {
    global rows
    lassign [netinfo $net] nn aliases
    puts $out "$kind\t$page\t$owner\t$port\t$nn\t$aliases\t$sheet"
    incr rows
}

set vi [$design NewViewsIter $status]
set v [$vi NextView $status]
while {$v ne "NULL"} {
    set sch [DboViewToDboSchematic $v]
    set sc [DboTclHelper_sMakeCString]
    catch {$sch GetName $sc}
    set sname [DboTclHelper_sGetConstCharPtr $sc]
    set pi [$sch NewPagesIter $status]
    set pg [$pi NextPage $status]
    while {$pg ne "NULL"} {
        set pc [DboTclHelper_sMakeCString]
        $pg GetName $pc
        set page [DboTclHelper_sGetConstCharPtr $pc]

        # 父页：层次块端口
        set pii [$pg NewPartInstsIter $status]
        set inst [$pii NextPartInst $status]
        while {$inst ne "NULL"} {
            set di [DboPartInstToDboDrawnInst $inst]
            if {$di ne "NULL"} {
                set rc [DboTclHelper_sMakeCString]
                catch {$di GetReference $rc}
                set ref [DboTclHelper_sGetConstCharPtr $rc]
                set pins [$di NewPinsIter $status]
                if {$pins ne "NULL"} {
                    set p [$pins NextPin $status]
                    while {$p ne "NULL"} {
                        set pn [DboTclHelper_sMakeCString]
                        catch {$p GetPinName $pn}
                        set net [$p GetNet $status]
                        emit $out blockport $page $ref [DboTclHelper_sGetConstCharPtr $pn] $net $sname
                        set p [$pins NextPin $status]
                    }
                    catch {delete_DboPartInstPinsIter $pins}
                }
            }
            set inst [$pii NextPartInst $status]
        }
        catch {delete_DboPagePartInstsIter $pii}

        # 子页：放置的端口
        set prt [$pg NewPortsIter $status]
        if {$prt ne "NULL"} {
            set po [$prt NextPort $status]
            while {$po ne "NULL"} {
                set pn [DboTclHelper_sMakeCString]
                catch {$po GetName $pn}
                set net [$po GetNet $status]
                emit $out sheetport $page "" [DboTclHelper_sGetConstCharPtr $pn] $net $sname
                set po [$prt NextPort $status]
            }
            catch {delete_DboPagePortsIter $prt}
        }

        set pg [$pi NextPage $status]
    }
    catch {delete_DboSchematicPagesIter $pi}
    set v [$vi NextView $status]
}
close $out
puts "PORTS_OK rows=$rows"
exit 0

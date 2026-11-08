{ Written by TestCases/tools/libs_survey.py: a define for each set of configurations where tests of libs_*.py fail. }
{$IF defined(VER150)}{$DEFINE LIBC0}{$IFEND}
{$IF defined(VER200)}{$DEFINE LIBC1}{$IFEND}
{$IF defined(VER300) and not defined(CPUX64)}{$DEFINE LIBC2}{$IFEND}
{$IF defined(VER300) and defined(CPUX64)}{$DEFINE LIBC3}{$IFEND}
{$IF defined(VER310) and not defined(CPUX64)}{$DEFINE LIBC4}{$IFEND}
{$IF defined(VER310) and defined(CPUX64)}{$DEFINE LIBC5}{$IFEND}
{$IF defined(VER320) and not defined(CPUX64)}{$DEFINE LIBC6}{$IFEND}
{$IF defined(VER320) and defined(CPUX64)}{$DEFINE LIBC7}{$IFEND}
{$IF defined(VER330) and not defined(CPUX64)}{$DEFINE LIBC8}{$IFEND}
{$IF defined(VER330) and defined(CPUX64)}{$DEFINE LIBC9}{$IFEND}
{$IF defined(VER340) and not defined(CPUX64)}{$DEFINE LIBC10}{$IFEND}
{$IF defined(VER340) and defined(CPUX64)}{$DEFINE LIBC11}{$IFEND}
{$IF defined(VER350) and not defined(CPUX64)}{$DEFINE LIBC12}{$IFEND}
{$IF defined(VER350) and defined(CPUX64)}{$DEFINE LIBC13}{$IFEND}
{$IF defined(VER360) and not defined(CPUX64) and not defined(PS_USECLASSICINVOKE)}{$DEFINE LIBC14}{$IFEND}
{$IF defined(VER360) and defined(CPUX64) and not defined(PS_USECLASSICINVOKE)}{$DEFINE LIBC15}{$IFEND}
{$IF defined(VER370) and not defined(CPUX64)}{$DEFINE LIBC16}{$IFEND}
{$IF defined(VER370) and defined(CPUX64)}{$DEFINE LIBC17}{$IFEND}
{$IF defined(VER360) and not defined(CPUX64) and defined(PS_USECLASSICINVOKE)}{$DEFINE LIBC18}{$IFEND}
{$IF defined(VER360) and defined(CPUX64) and defined(PS_USECLASSICINVOKE)}{$DEFINE LIBC19}{$IFEND}
{$IF defined(FPC) and not defined(CPUX86_64)}{$DEFINE LIBC20}{$IFEND}
{$IF defined(FPC) and defined(CPUX86_64) and defined(MSWINDOWS)}{$DEFINE LIBC21}{$IFEND}
{$IF defined(FPC) and defined(CPUX86_64) and defined(UNIX)}{$DEFINE LIBC22}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC6) or defined(LIBC7) or defined(LIBC8) or defined(LIBC9) or defined(LIBC10) or defined(LIBC11) or defined(LIBC2) or defined(LIBC3) or defined(LIBC12) or defined(LIBC13)}{$DEFINE LIBG_cf912e6d}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC6) or defined(LIBC7) or defined(LIBC8) or defined(LIBC9) or defined(LIBC10) or defined(LIBC11) or defined(LIBC2) or defined(LIBC3) or defined(LIBC12) or defined(LIBC13) or defined(LIBC14) or defined(LIBC18) or defined(LIBC15) or defined(LIBC19) or defined(LIBC16) or defined(LIBC17)}{$DEFINE LIBG_2db7dc8b}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC6) or defined(LIBC7) or defined(LIBC8) or defined(LIBC9) or defined(LIBC10) or defined(LIBC11) or defined(LIBC2) or defined(LIBC3) or defined(LIBC12) or defined(LIBC13) or defined(LIBC14) or defined(LIBC18) or defined(LIBC15) or defined(LIBC19) or defined(LIBC16) or defined(LIBC17) or defined(LIBC1)}{$DEFINE LIBG_2d1b7e89}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC6) or defined(LIBC7) or defined(LIBC8) or defined(LIBC9) or defined(LIBC10) or defined(LIBC11) or defined(LIBC2) or defined(LIBC3) or defined(LIBC12) or defined(LIBC13) or defined(LIBC14) or defined(LIBC18) or defined(LIBC15) or defined(LIBC19) or defined(LIBC16) or defined(LIBC17) or defined(LIBC1) or defined(LIBC0)}{$DEFINE LIBG_4e3b596c}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC6) or defined(LIBC7) or defined(LIBC8) or defined(LIBC9) or defined(LIBC10) or defined(LIBC11) or defined(LIBC2) or defined(LIBC3) or defined(LIBC12) or defined(LIBC13) or defined(LIBC14) or defined(LIBC18) or defined(LIBC15) or defined(LIBC19) or defined(LIBC16) or defined(LIBC17) or defined(LIBC1) or defined(LIBC0) or defined(LIBC22) or defined(LIBC20)}{$DEFINE LIBG_06ff7f9c}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC6) or defined(LIBC7) or defined(LIBC8) or defined(LIBC9) or defined(LIBC10) or defined(LIBC11) or defined(LIBC2) or defined(LIBC3) or defined(LIBC12) or defined(LIBC13) or defined(LIBC14) or defined(LIBC18) or defined(LIBC15) or defined(LIBC19) or defined(LIBC16) or defined(LIBC17) or defined(LIBC1) or defined(LIBC0) or defined(LIBC20) or defined(LIBC21)}{$DEFINE LIBG_dec6cacd}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC6) or defined(LIBC7) or defined(LIBC8) or defined(LIBC9) or defined(LIBC10) or defined(LIBC11) or defined(LIBC2) or defined(LIBC3) or defined(LIBC12) or defined(LIBC13) or defined(LIBC14) or defined(LIBC18) or defined(LIBC15) or defined(LIBC19) or defined(LIBC16) or defined(LIBC17) or defined(LIBC1) or defined(LIBC0) or defined(LIBC21)}{$DEFINE LIBG_b358270f}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC6) or defined(LIBC7) or defined(LIBC8) or defined(LIBC9) or defined(LIBC10) or defined(LIBC11) or defined(LIBC2) or defined(LIBC3) or defined(LIBC12) or defined(LIBC13) or defined(LIBC14) or defined(LIBC18) or defined(LIBC15) or defined(LIBC19) or defined(LIBC16) or defined(LIBC17) or defined(LIBC1) or defined(LIBC22) or defined(LIBC20) or defined(LIBC21)}{$DEFINE LIBG_6c424116}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC6) or defined(LIBC7) or defined(LIBC8) or defined(LIBC9) or defined(LIBC10) or defined(LIBC11) or defined(LIBC2) or defined(LIBC3) or defined(LIBC12) or defined(LIBC13) or defined(LIBC14) or defined(LIBC18) or defined(LIBC15) or defined(LIBC19) or defined(LIBC16) or defined(LIBC17) or defined(LIBC22) or defined(LIBC20) or defined(LIBC21)}{$DEFINE LIBG_31ca2703}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC6) or defined(LIBC7) or defined(LIBC8) or defined(LIBC9) or defined(LIBC10) or defined(LIBC11) or defined(LIBC2) or defined(LIBC3) or defined(LIBC12) or defined(LIBC13) or defined(LIBC14) or defined(LIBC15) or defined(LIBC16) or defined(LIBC17) or defined(LIBC1) or defined(LIBC0)}{$DEFINE LIBG_f80ffdf7}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC6) or defined(LIBC7) or defined(LIBC8) or defined(LIBC9) or defined(LIBC10) or defined(LIBC11) or defined(LIBC2) or defined(LIBC3) or defined(LIBC12) or defined(LIBC13) or defined(LIBC14) or defined(LIBC15) or defined(LIBC16) or defined(LIBC17) or defined(LIBC1) or defined(LIBC0) or defined(LIBC22) or defined(LIBC20)}{$DEFINE LIBG_fbb11d24}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC6) or defined(LIBC7) or defined(LIBC8) or defined(LIBC9) or defined(LIBC10) or defined(LIBC11) or defined(LIBC2) or defined(LIBC3) or defined(LIBC12) or defined(LIBC13) or defined(LIBC1) or defined(LIBC0)}{$DEFINE LIBG_47aee12a}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC6) or defined(LIBC7) or defined(LIBC8) or defined(LIBC9) or defined(LIBC10) or defined(LIBC11) or defined(LIBC2) or defined(LIBC3) or defined(LIBC12) or defined(LIBC13) or defined(LIBC1) or defined(LIBC0) or defined(LIBC21)}{$DEFINE LIBG_f465bb9e}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC6) or defined(LIBC7) or defined(LIBC2) or defined(LIBC3)}{$DEFINE LIBG_02e3ab9d}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC6) or defined(LIBC7) or defined(LIBC2) or defined(LIBC3) or defined(LIBC1) or defined(LIBC0) or defined(LIBC20) or defined(LIBC21)}{$DEFINE LIBG_e74bc572}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC2) or defined(LIBC3)}{$DEFINE LIBG_fd18144c}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC2) or defined(LIBC3) or defined(LIBC1)}{$DEFINE LIBG_ff809ea2}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC2) or defined(LIBC3) or defined(LIBC1) or defined(LIBC0)}{$DEFINE LIBG_570407de}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC5) or defined(LIBC2) or defined(LIBC3) or defined(LIBC1) or defined(LIBC0) or defined(LIBC22) or defined(LIBC20) or defined(LIBC21)}{$DEFINE LIBG_db74d708}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC6) or defined(LIBC8) or defined(LIBC10) or defined(LIBC2) or defined(LIBC12) or defined(LIBC14) or defined(LIBC18) or defined(LIBC16)}{$DEFINE LIBG_ed72cd14}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC6) or defined(LIBC8) or defined(LIBC10) or defined(LIBC2) or defined(LIBC12) or defined(LIBC14) or defined(LIBC18) or defined(LIBC16) or defined(LIBC1) or defined(LIBC0)}{$DEFINE LIBG_9093f806}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC6) or defined(LIBC8) or defined(LIBC10) or defined(LIBC2) or defined(LIBC12) or defined(LIBC14) or defined(LIBC18) or defined(LIBC16) or defined(LIBC1) or defined(LIBC0) or defined(LIBC22) or defined(LIBC20) or defined(LIBC21)}{$DEFINE LIBG_28643086}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC6) or defined(LIBC8) or defined(LIBC10) or defined(LIBC2) or defined(LIBC12) or defined(LIBC14) or defined(LIBC16)}{$DEFINE LIBG_0621167b}{$IFEND}
{$IF defined(LIBC4) or defined(LIBC2) or defined(LIBC18) or defined(LIBC1) or defined(LIBC0)}{$DEFINE LIBG_c9964041}{$IFEND}
{$IF defined(LIBC5) or defined(LIBC7) or defined(LIBC9) or defined(LIBC11) or defined(LIBC3) or defined(LIBC13) or defined(LIBC15) or defined(LIBC19) or defined(LIBC17)}{$DEFINE LIBG_c14e26ef}{$IFEND}
{$IF defined(LIBC5) or defined(LIBC7) or defined(LIBC9) or defined(LIBC3) or defined(LIBC20) or defined(LIBC21)}{$DEFINE LIBG_70ba303f}{$IFEND}
{$IF defined(LIBC6) or defined(LIBC7) or defined(LIBC8) or defined(LIBC9) or defined(LIBC10) or defined(LIBC11) or defined(LIBC12) or defined(LIBC13) or defined(LIBC14) or defined(LIBC18) or defined(LIBC15) or defined(LIBC19) or defined(LIBC16) or defined(LIBC17)}{$DEFINE LIBG_516a2b87}{$IFEND}
{$IF defined(LIBC10) or defined(LIBC11) or defined(LIBC12) or defined(LIBC13) or defined(LIBC14) or defined(LIBC18) or defined(LIBC15) or defined(LIBC19) or defined(LIBC16) or defined(LIBC17)}{$DEFINE LIBG_bcd90ced}{$IFEND}
{$IF defined(LIBC16) or defined(LIBC20)}{$DEFINE LIBG_eab836d2}{$IFEND}
{$IF defined(LIBC1) or defined(LIBC0)}{$DEFINE LIBG_50c38b25}{$IFEND}
{$IF defined(LIBC1) or defined(LIBC0) or defined(LIBC22) or defined(LIBC20) or defined(LIBC21)}{$DEFINE LIBG_1c984234}{$IFEND}
{$IF defined(LIBC1) or defined(LIBC0) or defined(LIBC21)}{$DEFINE LIBG_9b616f2f}{$IFEND}
{$IF defined(LIBC1) or defined(LIBC22) or defined(LIBC20) or defined(LIBC21)}{$DEFINE LIBG_4e577c55}{$IFEND}
{$IF defined(LIBC0)}{$DEFINE LIBG_94f5a64e}{$IFEND}
{$IF defined(LIBC0) or defined(LIBC22) or defined(LIBC20)}{$DEFINE LIBG_31db981b}{$IFEND}
{$IF defined(LIBC0) or defined(LIBC22) or defined(LIBC20) or defined(LIBC21)}{$DEFINE LIBG_53d3beae}{$IFEND}
{$IF defined(LIBC22)}{$DEFINE LIBG_8b1185f8}{$IFEND}
{$IF defined(LIBC22) or defined(LIBC20)}{$DEFINE LIBG_5a742da7}{$IFEND}
{$IF defined(LIBC22) or defined(LIBC20) or defined(LIBC21)}{$DEFINE LIBG_e3d5723c}{$IFEND}
{$IF defined(LIBC22) or defined(LIBC21)}{$DEFINE LIBG_b792ea78}{$IFEND}
{$IF defined(LIBC20)}{$DEFINE LIBG_8c5bb77e}{$IFEND}
{$IF defined(LIBC20) or defined(LIBC21)}{$DEFINE LIBG_14344584}{$IFEND}
{$IF defined(LIBC21)}{$DEFINE LIBG_c00d50fd}{$IFEND}

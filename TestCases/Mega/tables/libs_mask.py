"""uPSC_Mask, uPSR_Mask: the routines and constants of Delphi's MaskUtils the generated Mask library imports, one test per
routine of Delphi 13.2 under the guard of the spaces it is in, against Delphi. The host is sec_hostplug's (the late
libraries); the LCL's MaskEdit routines are sec_hostplugl's (gen_hostvcl.py), against Free Pascal. No mask here names a
date or time separator: the locale's would be in the result."""
from libsig import finish, routines, unique_names
from megagen import N

SECTION = 'libs_mask'
COMP = 'HK_Comp'
EXEC = 'HK_Exec'
ORACLE_UNITS = 'SysUtils, Classes, Types, Math, StrUtils, DateUtils, Variants, MaskUtils, MegaSink, MegaLibs0, MegaLibs'

GUARDS = {n: r.conds for n, r in unique_names(routines('uPSC_Mask.pas'))}
TESTED = set()
TESTS = []


def R(name, body, decl=''):
    """a routine of MaskUtils against Delphi"""
    TESTED.add(name)
    TESTS.append(N('f.' + name, body, decl, guard=['!FPC'] + list(GUARDS[name])))


PHONE = "'!(999) 000-0000;1;_'"
R('FormatMaskText', f"RS(FormatMaskText({PHONE}, '5551234567')); RS(FormatMaskText('000-00;1;_', '12345')); RS(FormatMaskText('000-00;0;_', '12345')); "
  "RS(FormatMaskText('>LL<ll;0;_', 'abCD')); RS(FormatMaskText('', 'free'));")
R('MaskGetMaskSave', "RB(MaskGetMaskSave('000;1;_')); RB(MaskGetMaskSave('000;0;_')); RB(MaskGetMaskSave('000'));")
R('MaskGetMaskBlank', "RC(MaskGetMaskBlank('000;1;*')); RC(MaskGetMaskBlank('000;1')); RC(MaskGetMaskBlank('000'));")
R('MaskGetFldSeparator', "RI(MaskGetFldSeparator('000;1;_')); RI(MaskGetFldSeparator('000')); RI(MaskGetFldSeparator('0\\;0;1;_'));")
R('PadInputLiterals', f"RS(PadInputLiterals({PHONE}, '555', '_')); RS(PadInputLiterals('000-00;1;_', '12-3', '*'));")
R('MaskOffsetToOffset', f"RI(MaskOffsetToOffset({PHONE}, 0)); RI(MaskOffsetToOffset({PHONE}, 2)); RI(MaskOffsetToOffset({PHONE}, 6));")
R('MaskOffsetToWideOffset', f"RI(MaskOffsetToWideOffset({PHONE}, 0)); RI(MaskOffsetToWideOffset({PHONE}, 2)); RI(MaskOffsetToWideOffset({PHONE}, 6));")
R('IsLiteralChar', f"RB(IsLiteralChar({PHONE}, 0)); RB(IsLiteralChar({PHONE}, 1)); RB(IsLiteralChar({PHONE}, 4)); RB(IsLiteralChar({PHONE}, 99));")
R('MaskGetCharType', f"RI(Ord(MaskGetCharType({PHONE}, 0))); RI(Ord(MaskGetCharType({PHONE}, 1))); RI(Ord(MaskGetCharType({PHONE}, 2))); "
  f"RI(Ord(MaskGetCharType({PHONE}, 5))); RI(Ord(MaskGetCharType('>L\\a;1;_', 2)));")
R('MaskGetCurrentDirectives', "d := MaskGetCurrentDirectives('>LL<ll', 1); RB(mdUpperCase in d); RB(mdLowerCase in d); "
  "d := MaskGetCurrentDirectives('>LL<ll', 4); RB(mdUpperCase in d); RB(mdLowerCase in d); d := MaskGetCurrentDirectives('!000', 2); RB(mdReverseDir in d);",
  'var d: TMaskDirectives;')
R('MaskIntlLiteralToChar', "RC(MaskIntlLiteralToChar('x')); RC(MaskIntlLiteralToChar('0'));")
R('OffsetToMaskOffset', f"RI(OffsetToMaskOffset({PHONE}, 0)); RI(OffsetToMaskOffset({PHONE}, 3)); RI(OffsetToMaskOffset({PHONE}, 8));")
R('MaskDoFormatText', f"RS(MaskDoFormatText({PHONE}, '5551234567', '_')); RS(MaskDoFormatText('000-00', '12345', '*')); "
  "RS(MaskDoFormatText('000-00;0;_', '12', '#'));")
# the constants (the hand-written uPSI_Mask had them; DefaultBlank, MaskFieldSeparator and MaskNoSave are variables of
# MaskUtils: their values when the library is registered)
TESTS.append(N('c.constants', "RC(DefaultBlank); RC(MaskFieldSeparator); RC(MaskNoSave); RC(mDirReverse); RC(mDirUpperCase); RC(mDirLowerCase); "
               "RC(mDirLiteral); RC(mMskAlpha); RC(mMskAlphaOpt); RC(mMskAlphaNum); RC(mMskAlphaNumOpt); RC(mMskAscii); RC(mMskAsciiOpt); "
               "RC(mMskNumeric); RC(mMskNumericOpt); RC(mMskNumSymOpt); RC(mMskTimeSeparator); RC(mMskDateSeparator);", guard=['!FPC']))
TESTS.append(N('t.TMaskCharType', 't := mcMask; RI(Ord(t)); t := mcField; RI(Ord(t));', 'var t: TMaskCharType;', guard=['!FPC']))

UNTESTED = sorted(set(GUARDS) - TESTED)
assert not UNTESTED, f'routines of Mask without a test: {UNTESTED}'

TESTS = finish(SECTION, TESTS)

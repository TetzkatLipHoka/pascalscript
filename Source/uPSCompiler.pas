unit uPSCompiler;

{$I PascalScript.inc}
interface


{$IFDEF DEBUG}
  {.$DEFINE IDE_DEBUG} // Optional
{$ENDIF}

{$IFDEF IDE_DEBUG}{$IFNDEF FPC}
  {$IF defined(CPUX86) or defined(CPUX64)}
    {.$DEFINE DEBUG_INT3} // Optional
  {$IFEND}
{$ENDIF ~FPC}{$ENDIF IDE_DEBUG}

uses
  {$IFDEF DELPHI7UP}Types,{$ENDIF}
  {$IFNDEF DELPHI3UP}{$IFNDEF PS_NOINTERFACES}{$IFNDEF LINUX}Windows, Ole2,{$ENDIF}
  {$ENDIF}{$ENDIF}SysUtils, TypInfo, uPSUtils;


type
{$IFNDEF PS_NOINTERFACES}
  TPSInterface = class;
{$ENDIF}

  TPSParameterMode = (pmIn, pmOut, pmInOut);
  TPSPascalCompiler = class;
  TPSType = class;
  TPSValue = class;
  TPSParameters = class;

  TPSSubOptType = (tMainBegin, tProcBegin, tSubBegin, tOneLiner, tifOneliner, tRepeat, tTry, tTryEnd,
    tCaseElse {$IFDEF PS_USESSUPPORT},tUnitInit, tUnitFinish {$ENDIF}); //nvds


  {TPSExternalClass is used when external classes need to be called}
  TPSCompileTimeClass = class;
  TPSAttributes = class;
  TPSAttribute = class;

  EPSCompilerException = class(Exception) end;

  TPSParameterDecl = class
  private
    FName: tbtString;
    FOrgName: tbtString;
    FMode: TPSParameterMode;
    FType: TPSType;
    {$IFDEF PS_USESSUPPORT}
    FDeclareUnit: tbtString;
    {$ENDIF}
    FDeclarePos: Cardinal;
    FDeclareRow: Cardinal;
    FDeclareCol: Cardinal;
    FHasDefault: Boolean;
    FDefaultValue: Pointer;
    FConst: Boolean;
    procedure SetName(const s: tbtString);
  public

    destructor Destroy; override;

    property Name: tbtString read FName;

    { the parameter has a default value: the constant DefaultValue (a
      PIfRVariant the parameter owns), or nil where DefaultValue is nil }
    property HasDefault: Boolean read FHasDefault write FHasDefault;

    property DefaultValue: Pointer read FDefaultValue write FDefaultValue;

    property OrgName: tbtString read FOrgName write SetName;

    { declared const: Mode is pmIn, as for a value parameter; a native call
      passes some types by reference then }
    property IsConst: Boolean read FConst write FConst;

    property aType: TPSType read FType write FType;

    property Mode: TPSParameterMode read FMode write FMode;

    {$IFDEF PS_USESSUPPORT}
    property DeclareUnit: tbtString read FDeclareUnit write FDeclareUnit;
    {$ENDIF}

    property DeclarePos: Cardinal read FDeclarePos write FDeclarePos;

    property DeclareRow: Cardinal read FDeclareRow write FDeclareRow;

    property DeclareCol: Cardinal read FDeclareCol write FDeclareCol;

  end;


  TPSParametersDecl = class
  private
    FParams: TPSList;
    FResult: TPSType;
    FOverload: Boolean;
    function GetParam(I: Longint): TPSParameterDecl;
    function GetParamCount: Longint;
  public

    property Params[I: Longint]: TPSParameterDecl read GetParam;

    property ParamCount: Longint read GetParamCount;


    function AddParam: TPSParameterDecl;

    procedure DeleteParam(I: Longint);


    property Result : TPSType read FResult write FResult;

    { declared with the directive overload: a call chooses among the
      routines of its name so declared }
    property Overload: Boolean read FOverload write FOverload;


    procedure Assign(Params: TPSParametersDecl);


    function Same(d: TPSParametersDecl): boolean;


    constructor Create;

    destructor Destroy; override;
  end;


  TPSRegProc = class(TObject)
  private
    FNameHash: Longint;
    FName: tbtString;
    FDecl: TPSParametersDecl;
    FExportName: Boolean;
    FImportDecl: tbtString;
    FOrgName: tbtString;
    FImportName: tbtString;
    FMethodItem: TObject;
    FSelfType: TPSType;
    {$IFDEF PS_USESSUPPORT}
    FDeclareUnit: tbtString;
    {$ENDIF}
    procedure SetName(const Value: tbtString);
    function GetImportName: tbtString;
    procedure SetImportName(const Value: tbtString);
  public

    { the method or constructor of a host class this routine calls, or nil }
    property MethodItem: TObject read FMethodItem write FMethodItem;

    { a member of a value of this type, function TRect.Width: the routine takes the value as Self, by reference,
      before its parameters; nil for any other routine }
    property SelfType: TPSType read FSelfType write FSelfType;

    { the name the run time binds the routine by: Name, or for an overload
      after the first one Name$n, unless the host gives another (in upper case) }
    property ImportName: tbtString read GetImportName write SetImportName;

    property OrgName: tbtString read FOrgName write FOrgName;
  
    property Name: tbtString read FName write SetName;

    property NameHash: Longint read FNameHash;
  
    property Decl: TPSParametersDecl read FDecl;
  
    property ExportName: Boolean read FExportName write FExportName;
  
    property ImportDecl: tbtString read FImportDecl write FImportDecl;

    {$IFDEF PS_USESSUPPORT}
    { the module being compiled when the host registered the routine: System,
      or a unit whose uses clause entry the host's OnUses is answering }
    property DeclareUnit: tbtString read FDeclareUnit write FDeclareUnit;
    {$ENDIF}


    constructor Create;

    destructor Destroy; override;
  end;

  PIFPSRegProc = TPSRegProc;

  PIfRVariant = ^TIfRVariant;

  TIfRVariant = record

    FType: TPSType;
    case Byte of
      btU8:            (tU8: TbtU8);
      btS8:            (tS8: TbtS8);
      btU16:           (tU16: TbtU16);
      btS16:           (tS16: TbtS16);
      btU32:           (tU32: TbtU32);
      btS32:           (tS32: TbtS32);
      btSingle:        (tSingle: TbtSingle);
      btDouble:        (tDouble: TbtDouble);
      btExtended:      (tExtended: TbtExtended);
      btCurrency:      (tCurrency: TbtCurrency);
      btString:        (tString: Pointer);
      {$IFNDEF PS_NOINT64}
      btS64:           (tS64: TbtS64);
      {$ENDIF}
      {$IFNDEF PS_NOUINT64}
      btU64:           (tU64: TbtU64);
      {$ENDIF}
      btChar:          (tChar: TbtChar);
      {$IFNDEF PS_NOWIDESTRING}
      btWideString:    (tWideString: Pointer);
      btWideChar:      (tWideChar: TbtWideChar);
      {$ENDIF}
      btType:          (tType: TPSType);
      btUnicodeString: (tUniString: Pointer);
  end;

  TPSRecordFieldTypeDef = class
  private
    FFieldOrgName: tbtString;
    FFieldName: tbtString;
    FFieldNameHash: Longint;
    FType: TPSType;
    procedure SetFieldOrgName(const Value: tbtString);
  public

    property FieldOrgName: tbtString read FFieldOrgName write SetFieldOrgName;

    property FieldName: tbtString read FFieldName;

    property FieldNameHash: Longint read FFieldNameHash;

    property aType: TPSType read FType write FType;
  end;

  PIFPSRecordFieldTypeDef = TPSRecordFieldTypeDef;

  TPSType = class
  private
    FNameHash: Longint;
    FName: tbtString;
    FBaseType: TPSBaseType;
    {$IFDEF PS_USESSUPPORT}
    FDeclareUnit: tbtString;
    {$ENDIF}
    FDeclarePos: Cardinal;
    FDeclareRow: Cardinal;
    FDeclareCol: Cardinal;
    FUsed: Boolean;
    FExportName: Boolean;
    FOriginalName: tbtString;
    FAttributes: TPSAttributes;
    FFinalTypeNo: cardinal;
    procedure SetName(const Value: tbtString);
  public

    constructor Create;

    destructor Destroy; override;

    property Attributes: TPSAttributes read FAttributes;


    property FinalTypeNo: cardinal read FFinalTypeNo;


    property OriginalName: tbtString read FOriginalName write FOriginalName;

    property Name: tbtString read FName write SetName;

    property NameHash: Longint read FNameHash;

    property BaseType: TPSBaseType read FBaseType write FBaseType;

    {$IFDEF PS_USESSUPPORT}
    property DeclareUnit: tbtString read FDeclareUnit write FDeclareUnit;
    {$ENDIF}

    property DeclarePos: Cardinal read FDeclarePos write FDeclarePos;

    property DeclareRow: Cardinal read FDeclareRow write FDeclareRow;

    property DeclareCol: Cardinal read FDeclareCol write FDeclareCol;

    property Used: Boolean read FUsed;

    property ExportName: Boolean read FExportName write FExportName;

    procedure Use;
  end;


  PIFPSType = TPSType;

  TPSVariantType = class(TPSType)
  public
    function GetDynInvokeProcNo(Owner: TPSPascalCompiler; const Name: tbtString; Params: TPSParameters): Cardinal; virtual;
    function GetDynIvokeSelfType(Owner: TPSPascalCompiler): TPSType; virtual;
    function GetDynInvokeParamType(Owner: TPSPascalCompiler): TPSType; virtual;
    function GetDynIvokeResulType(Owner: TPSPascalCompiler): TPSType; virtual;
  end;


  TPSRecordVariants = array of Longint;

  TPSRecordType = class(TPSType)
  private
    FRecordSubVals: TPSList;
    FPacked: Boolean;
    FVariants: TPSRecordVariants;
  public

    { a variant record's structure, which the run time lays it out by; empty for any other. A field list is
      its count of fields and 0, or 1 for a variant part after them; a part is 0, or 1 for a tag, its count
      of arms and each arm, a field list. The fields are the record's, in their order }
    property Variants: TPSRecordVariants read FVariants write FVariants;

    { declared packed: no gaps between the fields, the run time aligns
      them otherwise }
    property IsPacked: Boolean read FPacked write FPacked;

    constructor Create;

    destructor Destroy; override;

    function RecValCount: Longint;

    function RecVal(I: Longint): PIFPSRecordFieldTypeDef;

    function AddRecVal: PIFPSRecordFieldTypeDef;
  end;

  TPSClassType = class(TPSType)
  private
    FCL: TPSCompiletimeClass;
  public

    property Cl: TPSCompileTimeClass read FCL write FCL;
  end;
  TPSExternalClass = class;
  TPSUndefinedClassType = class(TPSType)
  private
    FExtClass: TPSExternalClass;
  public
    property ExtClass: TPSExternalClass read FExtClass write FExtClass;
  end;
{$IFNDEF PS_NOINTERFACES}

  TPSInterfaceType = class(TPSType)
  private
    FIntf: TPSInterface;
  public

    property Intf: TPSInterface read FIntf write FIntf;
  end;
{$ENDIF}


  TPSProceduralType = class(TPSType)
  private
    FProcDef: TPSParametersDecl;
  public

    property ProcDef: TPSParametersDecl read FProcDef;

    constructor Create;

    destructor Destroy; override;
  end;

  TPSArrayType = class(TPSType)
  private
    FArrayTypeNo: TPSType;
  public

    property ArrayTypeNo: TPSType read FArrayTypeNo write FArrayTypeNo;
  end;

  TPSStaticArrayType = class(TPSArrayType)
  private
    FStartOffset: Longint;
    FLength: Cardinal;
  public

    property StartOffset: Longint read FStartOffset write FStartOffset;

    property Length: Cardinal read FLength write FLength;
  end;

  TPSSetType = class(TPSType)
  private
    FSetType: TPSType;
    function GetByteSize: Longint;
    function GetBitSize: Longint;
  public

    property SetType: TPSType read FSetType write FSetType;

    property ByteSize: Longint read GetByteSize;

    property BitSize: Longint read GetBitSize;
  end;

  TPSTypeLink = class(TPSType)
  private
    FLinkTypeNo: TPSType;
  public

    property LinkTypeNo: TPSType read FLinkTypeNo write FLinkTypeNo;
  end;

  TKMPSEnumSize = (es8Bit, es16bit, es32bit);

  TPSEnumType = class(TPSType)
  private
    FHighValue: Cardinal;
    FEnumSize: TKMPSEnumSize;
    FLowValue: Longint;
    FMinSize: Byte;
    procedure SetHighValue(const aHighValue: Cardinal);
  public
    property EnumSize: TKMPSEnumSize read FEnumSize write FEnumSize;
    { the greatest member; a Longint where LowValue is below 0: HighOrd }
    property HighValue: Cardinal read FHighValue write SetHighValue;
    { the least member, 0 but where a declaration gives values (a = -1) }
    property LowValue: Longint read FLowValue write FLowValue;
    { the least size in bytes ($Z, $MINENUMSIZE): 1, 2 or 4 }
    property MinSize: Byte read FMinSize write FMinSize;
    function HighOrd: Longint;
    { the integer type the run time keeps it in, sized as Delphi sizes it: the least of
      U8, U16, U32 (S8, S16, S32 below 0) that holds LowValue..HighOrd and MinSize }
    function OrdBaseType: TPSBaseType;
    function OrdSize: Cardinal;
  end;


  TPSProcedure = class
  private
    FAttributes: TPSAttributes;
  public

    property Attributes: TPSAttributes read FAttributes;


    constructor Create;

    destructor Destroy; override;
  end;

  TPSAttributeType = class;

  TPSAttributeTypeField = class
  private
    FOwner: TPSAttributeType;
    FFieldOrgName: tbtString;
    FFieldName: tbtString;
    FFieldNameHash: Longint;
    FFieldType: TPSType;
    FHidden: Boolean;
    procedure SetFieldOrgName(const Value: tbtString);
  public

    constructor Create(AOwner: TPSAttributeType);

    property Owner: TPSAttributeType read FOwner;

    property FieldOrgName: tbtString read FFieldOrgName write SetFieldOrgName;

    property FieldName: tbtString read FFieldName;

    property FieldNameHash: Longint read FFieldNameHash;

    property FieldType: TPSType read FFieldType write FFieldType;

    property Hidden: Boolean read FHidden write FHidden;
  end;

  TPSApplyAttributeToType = function (Sender: TPSPascalCompiler; aType: TPSType; Attr: TPSAttribute): Boolean;

  TPSApplyAttributeToProc = function (Sender: TPSPascalCompiler; aProc: TPSProcedure; Attr: TPSAttribute): Boolean;
  { An attribute type }
  TPSAttributeType = class(TPSType)
  private
    FFields: TPSList;
    FName: tbtString;
    FOrgname: tbtString;
    FNameHash: Longint;
    FAAProc: TPSApplyAttributeToProc;
    FAAType: TPSApplyAttributeToType;
    function GetField(I: Longint): TPSAttributeTypeField;
    function GetFieldCount: Longint;
    procedure SetName(const s: tbtString);
  public

    property OnApplyAttributeToType: TPSApplyAttributeToType read FAAType write FAAType;

    property OnApplyAttributeToProc: TPSApplyAttributeToProc read FAAProc write FAAProc;

    property Fields[i: Longint]: TPSAttributeTypeField read GetField;

    property FieldCount: Longint read GetFieldCount;

    procedure DeleteField(I: Longint);

    function AddField: TPSAttributeTypeField;

    property Name: tbtString read FName;

    property OrgName: tbtString read FOrgName write SetName;

    property NameHash: Longint read FNameHash;

    constructor Create;

    destructor Destroy; override;
  end;

  TPSAttribute = class
  private
    FAttribType: TPSAttributeType;
    FValues: TPSList;
    {$IFDEF PS_USESSUPPORT}
    FDeclareUnit: tbtString;
    {$ENDIF}
    FDeclarePos: Cardinal;
    FDeclareRow: Cardinal;
    FDeclareCol: Cardinal;
    function GetValueCount: Longint;
    function GetValue(I: Longint): PIfRVariant;
  public

    constructor Create(AttribType: TPSAttributeType);

    procedure Assign(Item: TPSAttribute);

    property AType: TPSAttributeType read FAttribType;

    property Count: Longint read GetValueCount;

    property Values[i: Longint]: PIfRVariant read GetValue; default;

    {$IFDEF PS_USESSUPPORT}
    property DeclareUnit: tbtString read FDeclareUnit write FDeclareUnit;
    {$ENDIF}

    property DeclarePos: Cardinal read FDeclarePos write FDeclarePos;

    property DeclareRow: Cardinal read FDeclareRow write FDeclareRow;

    property DeclareCol: Cardinal read FDeclareCol write FDeclareCol;

    procedure DeleteValue(i: Longint);

    function AddValue(v: PIFRVariant): Longint;

    destructor Destroy; override;
  end;


  TPSAttributes = class
  private
    FItems: TPSList;
    function GetCount: Longint;
    function GetItem(I: Longint): TPSAttribute;
  public

    procedure Assign(attr: TPSAttributes; Move: Boolean);

    property Count: Longint read GetCount;

    property Items[i: Longint]: TPSAttribute read GetItem; default;

    procedure Delete(i: Longint);

    function Add(AttribType: TPSAttributeType): TPSAttribute;

    function FindAttribute(const Name: tbtString): TPSAttribute;

    constructor Create;

    destructor Destroy; override;
  end;

 
  TPSProcVar = class
  private
    FNameHash: Longint;
    FName: tbtString;
    FOrgName: tbtString;
    FType: TPSType;
    FUsed: Boolean;
    {$IFDEF PS_USESSUPPORT}
    FDeclareUnit: tbtString;
    {$ENDIF}
    FDeclarePos, FDeclareRow, FDeclareCol: Cardinal;
    procedure SetName(const Value: tbtString);
  public

    property OrgName: tbtString read FOrgName write FOrgname;

    property NameHash: Longint read FNameHash;

    property Name: tbtString read FName write SetName;

    property AType: TPSType read FType write FType;

    property Used: Boolean read FUsed;

    {$IFDEF PS_USESSUPPORT}
    property DeclareUnit: tbtString read FDeclareUnit write FDeclareUnit;
    {$ENDIF}

    property DeclarePos: Cardinal read FDeclarePos write FDeclarePos;

    property DeclareRow: Cardinal read FDeclareRow write FDeclareRow;

    property DeclareCol: Cardinal read FDeclareCol write FDeclareCol;

    procedure Use;
  end;

  PIFPSProcVar = TPSProcVar;

  TPSExternalProcedure = class(TPSProcedure)
  private
    FRegProc: TPSRegProc;
    {$IFDEF PS_USESSUPPORT}
    FDeclareUnit: tbtString;
    {$ENDIF}
  public

    property RegProc: TPSRegProc read FRegProc write FRegProc;
    {$IFDEF PS_USESSUPPORT}
    { the module that declared it: a script module's own external routine, or
      the module a host's routine the script uses was registered under }
    property DeclareUnit: tbtString read FDeclareUnit write FDeclareUnit;
    {$ENDIF}
  end;


  TPSInternalProcedure = class(TPSProcedure)
  private
    FForwarded: Boolean;
    FData: TbtAnsiString; // compiled bytecode: always a byte string
    FNameHash: Longint;
    FName: tbtString;
    FDecl: TPSParametersDecl;
    FProcVars: TPSList;
    FUsed: Boolean;
    FOutputDeclPosition: Cardinal;
    FResultUsed: Boolean;
    FLabels: TIfStringList;
    FGotos: TIfStringList;
    { the stack depth (ProcVars.Count) where each label is set, by its index in
      FLabels: what a goto out of a for, while, repeat, case or with pops }
    FLabelDepths: array of Longint;
    FDeclareRow: Cardinal;
    {$IFDEF PS_USESSUPPORT}
    FDeclareUnit: tbtString;
    {$ENDIF}
    FDeclarePos: Cardinal;
    FDeclareCol: Cardinal;
    FOriginalName: tbtString;
    procedure SetName(const Value: tbtString);
  public

    constructor Create;

    destructor Destroy; override;
    {Attributes}


    property Forwarded: Boolean read FForwarded write FForwarded;

    property Data: TbtAnsiString read FData write FData;

    property Decl: TPSParametersDecl read FDecl;

    property OriginalName: tbtString read FOriginalName write FOriginalName;

    property Name: tbtString read FName write SetName;

    property NameHash: Longint read FNameHash;

    property ProcVars: TPSList read FProcVars;

    property Used: Boolean read FUsed;

    {$IFDEF PS_USESSUPPORT}
    property DeclareUnit: tbtString read FDeclareUnit write FDeclareUnit;
    {$ENDIF}

    property DeclarePos: Cardinal read FDeclarePos write FDeclarePos;

    property DeclareRow: Cardinal read FDeclareRow write FDeclareRow;

    property DeclareCol: Cardinal read FDeclareCol write FDeclareCol;

    property OutputDeclPosition: Cardinal read FOutputDeclPosition write FOutputDeclPosition;

    property ResultUsed: Boolean read FResultUsed;


    property Labels: TIfStringList read FLabels;

    property Gotos: TIfStringList read FGotos;

    procedure Use;

    procedure ResultUse;
  end;

  TPSVar = class
  private
    FNameHash: Longint;
    FOrgName: tbtString;
    FName: tbtString;
    FType: TPSType;
    FUsed: Boolean;
    FExportName: tbtString;
    FDeclareRow: Cardinal;
    {$IFDEF PS_USESSUPPORT}
    FDeclareUnit: tbtString;
    {$ENDIF}
    FDeclarePos: Cardinal;
    FDeclareCol: Cardinal;
    FSaveAsPointer: Boolean;
    procedure SetName(const Value: tbtString);
  public

    property SaveAsPointer: Boolean read FSaveAsPointer write FSaveAsPointer;

    property ExportName: tbtString read FExportName write FExportName;

    property Used: Boolean read FUsed;

    property aType: TPSType read FType write FType;

    property OrgName: tbtString read FOrgName write FOrgName;

    property Name: tbtString read FName write SetName;

    property NameHash: Longint read FNameHash;

    {$IFDEF PS_USESSUPPORT}
    property DeclareUnit: tbtString read FDeclareUnit write FDeclareUnit;
    {$ENDIF}

    property DeclarePos: Cardinal read FDeclarePos write FDeclarePos;

    property DeclareRow: Cardinal read FDeclareRow write FDeclareRow;

    property DeclareCol: Cardinal read FDeclareCol write FDeclareCol;

    procedure Use;
  end;

  PIFPSVar = TPSVar;

  TPSConstant = class
  private

    FOrgName: tbtString;

    FNameHash: Longint;

    FName: tbtString;

    FDeclareRow: Cardinal;
    {$IFDEF PS_USESSUPPORT}
    FDeclareUnit: tbtString;
    {$ENDIF}
    FDeclarePos: Cardinal;
    FDeclareCol: Cardinal;

    FValue: PIfRVariant;
    { the real literal's text when a script declared the constant as one, as
      for TPSValueData, and the value it was read as: the text stands for the
      constant only while it holds that value (_ConstantRealText) }
    FRealText: tbtString;
    FRealTextValue: Extended;
    procedure SetName(const Value: tbtString);
  public

    property OrgName: tbtString read FOrgName write FOrgName;

    property Name: tbtString read FName write SetName;

    property NameHash: Longint read FNameHash;

    property Value: PIfRVariant read FValue write FValue;

    {$IFDEF PS_USESSUPPORT}
    property DeclareUnit: tbtString read FDeclareUnit write FDeclareUnit;
    {$ENDIF}

    property DeclarePos: Cardinal read FDeclarePos write FDeclarePos;

    property DeclareRow: Cardinal read FDeclareRow write FDeclareRow;

    property DeclareCol: Cardinal read FDeclareCol write FDeclareCol;


    procedure SetSet(const val);


    procedure SetInt(const Val: Longint);

    procedure SetUInt(const Val: Cardinal);
    {$IFNDEF PS_NOINT64}

    procedure SetInt64(const Val: Int64);
    {$ENDIF}

    {$IFNDEF PS_NOUINT64}

    procedure SetUInt64(const Val: UInt64);
    {$ENDIF}

    procedure SetString(const Val: tbtString);

    procedure SetChar(c: tbtChar);
    {$IFNDEF PS_NOWIDESTRING}

    procedure SetWideChar(const val: WideChar);

    procedure SetWideString(const val: tbtwidestring);
    procedure SetUnicodeString(const val: tbtunicodestring);
    {$ENDIF}

    procedure SetExtended(const Val: Extended);


    destructor Destroy; override;
  end;

  PIFPSConstant = TPSConstant;

  TPSPascalCompilerErrorType = (
    ecUnknownIdentifier,
    ecIdentifierExpected,
    ecCommentError,
    ecStringError,
    ecCharError,
    ecSyntaxError,
    ecUnexpectedEndOfFile,
    ecSemicolonExpected,
    ecBeginExpected,
    ecPeriodExpected,
    ecDuplicateIdentifier,
    ecColonExpected,
    ecUnknownType,
    ecCloseRoundExpected,
    ecTypeMismatch,
    ecInternalError,
    ecAssignmentExpected,
    ecThenExpected,
    ecDoExpected,
    ecNoResult,
    ecOpenRoundExpected,
    ecCommaExpected,
    ecToExpected,
    ecIsExpected,
    ecOfExpected,
    ecCloseBlockExpected,
    ecVariableExpected,
    ecStringExpected,
    ecEndExpected,
    ecUnSetLabel,
    ecNotInLoop,
    ecInvalidJump,
    ecOpenBlockExpected,
    ecWriteOnlyProperty,
    ecReadOnlyProperty,
    ecClassTypeExpected,
    ecCustomError,
    ecDivideByZero,
    ecMathError,
    ecUnsatisfiedForward,
    ecForwardParameterMismatch,
    ecInvalidnumberOfParameters
    {$IFDEF PS_USESSUPPORT}
    , ecNotAllowed,
    ecUnitNotFoundOrContainsErrors,
    ecCrossReference
    {$ENDIF}
    , ecUnClosedAttributes
    );

  TPSPascalCompilerHintType = (
    ehVariableNotUsed,
    ehFunctionNotUsed,
    ehCustomHint
    );

  TPSPascalCompilerWarningType = (
    ewCalculationAlwaysEvaluatesTo,
    ewIsNotNeeded,
    ewAbstractClass,
    ewCustomWarning
  );

  TPSPascalCompilerMessage = class
  protected

    FRow: Cardinal;

    FCol: Cardinal;

    FModuleName: tbtString;

    FParam: tbtString;

    FPosition: Cardinal;

    FPlaced: Boolean;

    procedure SetParserPos(Parser: TPSPascalParser);
  public

    property ModuleName: tbtString read FModuleName write FModuleName;

    property Param: tbtString read FParam write FParam;

    property Pos: Cardinal read FPosition write FPosition;

    property Row: Cardinal read FRow write FRow;

    property Col: Cardinal read FCol write FCol;

    { the preprocessor has placed the message in the file it is in: it is
      placed once (clear it to have a message moved back to a place in the
      preprocessed text placed again) }
    property Placed: Boolean read FPlaced write FPlaced;

    function ErrorType: tbtString; virtual; abstract;

    procedure SetCustomPos(Pos, Row, Col: Cardinal);

    function MessageToString: tbtString; virtual;

    function ShortMessageToString: tbtString; virtual; abstract;
  end;

  TPSPascalCompilerError = class(TPSPascalCompilerMessage)
  protected

    FError: TPSPascalCompilerErrorType;
  public

    property Error: TPSPascalCompilerErrorType read FError;

    function ErrorType: tbtString; override;
    function ShortMessageToString: tbtString; override;
  end;

  TPSPascalCompilerHint = class(TPSPascalCompilerMessage)
  protected

    FHint: TPSPascalCompilerHintType;
  public

    property Hint: TPSPascalCompilerHintType read FHint;

    function ErrorType: tbtString; override;
    function ShortMessageToString: tbtString; override;
  end;

  TPSPascalCompilerWarning = class(TPSPascalCompilerMessage)
  protected

    FWarning: TPSPascalCompilerWarningType;
  public

    property Warning: TPSPascalCompilerWarningType read FWarning;

    function ErrorType: tbtString; override;
    function ShortMessageToString: tbtString; override;
  end;
  TPSDuplicCheck = set of (dcTypes, dcProcs, dcVars, dcConsts);

  TPSBlockInfo = class
  private
    FOwner: TPSBlockInfo;
    FWithList: TPSList;
    FProcNo: Cardinal;
    FProc: TPSInternalProcedure;
    FSubType: TPSSubOptType;
  public

    property WithList: TPSList read FWithList;

    property ProcNo: Cardinal read FProcNo write FProcNo;

    property Proc: TPSInternalProcedure read FProc write FProc;

    property SubType: TPSSubOptType read FSubType write FSubType;

    procedure Clear;

    constructor Create(Owner: TPSBlockInfo);

    destructor Destroy; override;
  end;



  TPSBinOperatorType = (otAdd, otSub, otMul, otDiv, otMod, otShl, otShr, otAnd, otOr, otXor, otAs, otIntDiv,
                          otGreaterEqual, otLessEqual, otGreater, otLess, otEqual,
                          otNotEqual, otIs, otIn);

  TPSUnOperatorType = (otNot, otMinus, otCast);

  TPSOnUseVariable = procedure (Sender: TPSPascalCompiler; VarType: TPSVariableType; VarNo: Longint; ProcNo, Position: Cardinal; const PropData: tbtString);
  
  TPSOnUseRegProc = procedure (Sender: TPSPascalCompiler; Position: Cardinal; const Name: tbtString);
  
  TPSOnUses = function(Sender: TPSPascalCompiler; const Name: tbtString): Boolean;

  TPSOnExportCheck = function(Sender: TPSPascalCompiler; Proc: TPSInternalProcedure; const ProcDecl: tbtString): Boolean;
  
  TPSOnAddType = procedure(Sender: TPSPascalCompiler; var aType: TPSType);

  TPSOnAddGlobalVar = procedure(Sender: TPSPascalCompiler; var aGlobalVar: TPSVar);

  {$IFNDEF PS_USESSUPPORT}
  TPSOnWriteLineEvent = function (Sender: TPSPascalCompiler; Position: Cardinal): Boolean;
  TPSOnWriteLine2Event = function (Sender: TPSPascalCompiler; Position: Cardinal; IsProcExit: Boolean): Boolean;
  {$ELSE}
  TPSOnWriteLineEvent = function (Sender: TPSPascalCompiler; FileName: tbtString; Position: Cardinal): Boolean;
  TPSOnWriteLine2Event = function (Sender: TPSPascalCompiler; FileName: tbtString; Position: Cardinal; IsProcExit: Boolean): Boolean;
  {$ENDIF}

  TPSOnExternalProc = function (Sender: TPSPascalCompiler; Decl: TPSParametersDecl; const Name, FExternal: tbtString): TPSRegProc;

  TPSOnTranslateLineInfoProc = procedure (Sender: TPSPascalCompiler; var Pos, Row, Col: Cardinal; var Name: tbtString);
  TPSOnNotify = function (Sender: TPSPascalCompiler): Boolean;

  TPSOnFunction = procedure(name: tbtString; Pos, Row, Col: Integer) of object;

  TPSOnAddFunction = procedure(Declaration: tbtString) of object;

  TPSPropType = (iptRW, iptR, iptW);

  TPSPascalCompiler = class
  protected
    FAnyString: TPSType;
    FHighProc: TPSRegProc;
    FReplicateProc: TPSRegProc;
    FStringOfCharProc: TPSRegProc;
    FLowProc: TPSRegProc;
    FIncludeProc: TPSRegProc;
    FExcludeProc: TPSRegProc;
    FAnyMethod: TPSType;
    FUnitName: tbtString;
    FID: Pointer;
    FOnExportCheck: TPSOnExportCheck;
    FDefaultBoolType: TPSType;
    FPointerType: TPSType;
    FRegProcs: TPSList;
    FConstants: TPSList;
    FProcs: TPSList;
    FTypes: TPSList;
    FAttributeTypes: TPSList;
    FVars: TPSList;
    FOutput: TbtAnsiString; // compiled bytecode: always a byte string
    FParser: TPSPascalParser;
    FParserHadError: Boolean;
    FMessages: TPSList;
    FOnUses: TPSOnUses;
    FUtf8Decode: Boolean;
    FIsUnit: Boolean;
    FAllowNoBegin: Boolean;
    FAllowNoEnd: Boolean;
    FAllowUnit: Boolean;
    FAllowDuplicateRegister : Boolean;
    FBooleanShortCircuit: Boolean;
    FScopedEnums: Boolean;
    FMinEnumSize: Byte;
    FInEnumValue: Boolean;
    { |COMBINE|WIDTH|: the names of the members of types registered, class function TPath.Combine, function
      TRect.Width }
    FMemberNames: tbtString;
    FStrictPropertyRegistration: Boolean;
    FDebugOutput: tbtString;
    FOnExternalProc: TPSOnExternalProc;
    FOnUseVariable: TPSOnUseVariable;
    FOnUseRegProc: TPSOnUseRegProc;
    { the routine whose local declarations are being read, or nil }
    FDeclaringProc: TPSInternalProcedure;
    FOnBeforeOutput: TPSOnNotify;
    FOnBeforeCleanup: TPSOnNotify;
    FOnWriteLine: TPSOnWriteLineEvent;
    FOnWriteLine2: TPSOnWriteLine2Event;
    FContinueOffsets, FBreakOffsets: TPSList;
    FOnTranslateLineInfo: TPSOnTranslateLineInfoProc;
    FAutoFreeList: TPSList;
    FClasses: TPSList;
    FOnFunctionStart: TPSOnFunction;
    FOnFunctionEnd: TPSOnFunction;
    FAttributesOpenTokenID, FAttributesCloseTokenID: TPsPasToken;
    FOnAddFunction : TPSOnAddFunction;
    FOnAddType: TPSOnAddType;
    FOnAddGlobalVar: TPSOnAddGlobalVar;
    {$IF NOT Defined( PS_NOINT64 ) AND NOT Defined( PS_NOUINT64 )}
    FExecIs64Bit: Boolean;
    {$IFEND}

		{ the procedure's stack depth (its ProcVars count) where the innermost loop's body begins: Break and
		  Continue pop every value above it that no exception frame they leave removes }
		FLoopStackDepth: Integer;
		{ the stack depth where the outermost try statement within that loop begins: the frames a Break or
		  Continue leaves remove the values above it (cm_poexh 4) }
		FLoopTryDepth: Longint;
		FTryCount: Integer;
    FExceptFinallyCount: Integer;


    {$IFDEF PS_USESSUPPORT}
    FUnitInits : TPSList; //nvds
    FUnitFinits: TPSList; //nvds
    FUses      : TPSStringList;
    fUnits     : TPSUnitList;
    fUnit      : TPSUnit;
    fModule    : tbtString;
    { while a uses clause asks for a unit: the asking module and its parser
      -- a message made with that parser current is that module's }
    fUsesModule: tbtString;
    fUsesParser: TPSPascalParser;
    {$ENDIF}
    fInCompile : Integer;
{$IFNDEF PS_NOINTERFACES}
    FInterfaces: TPSList;
{$ENDIF}

    FCurrUsedTypeNo: Cardinal;
    FGlobalBlock: TPSBlockInfo;
    { the real literal's text of the constant ReadConstant read last, as for
      TPSValueData }
    FConstRealText: tbtString;

    { one compilation of s: Compile's, which passes an exception out of it on
      after releasing what it made }
    function CompileText(const s: tbtString): Boolean;
    { what a compilation made, released when it ends: normally, on an error
      or by an exception }
    procedure ReleaseCompileState;

    function IsBoolean(aType: TPSType): Boolean;
    {$IFNDEF PS_NOWIDESTRING}

    function GetWideString(Src: PIfRVariant; var s: Boolean): tbtwidestring;
    function GetUnicodeString(Src: PIfRVariant; var s: Boolean): tbtunicodestring;
    {$ENDIF}
    function PreCalc(FUseUsedTypes: Boolean; Var1Mod: Byte; var1: PIFRVariant; Var2Mod: Byte;
      Var2: PIfRVariant; Cmd: TPSBinOperatorType; Pos, Row, Col: Cardinal): Boolean;
    function DoPreCalc(FUseUsedTypes: Boolean; Var1Mod: Byte; var1: PIFRVariant; Var2Mod: Byte;
      Var2: PIfRVariant; Cmd: TPSBinOperatorType; Pos, Row, Col: Cardinal): Boolean;

    function FindBaseType(BaseType: TPSBaseType): TPSType;

    function IsIntBoolType(aType: TPSType): Boolean;
    procedure AddMemberProperty(const TypeName, PropertyName, PropertyType: tbtString; PropAC: TPSPropType;
      aStatic: Boolean);
    function GetTypeCopyLink(p: TPSType): TPSType;

    function at2ut(p: TPSType): TPSType;
    procedure UseProc(procdecl: TPSParametersDecl);


    function GetMsgCount: Longint;

    function GetMsg(l: Longint): TPSPascalCompilerMessage;


    function MakeExportDecl(decl: TPSParametersDecl): tbtString;


    procedure DefineStandardTypes;

    procedure DefineStandardProcedures;

    function ReadReal(const s: tbtString): PIfRVariant;
    function ReadString: PIfRVariant;
    function ReadInteger(const s: tbtString): PIfRVariant;
    function ReadAttributes(Dest: TPSAttributes): Boolean;
    function ReadConstant(FParser: TPSPascalParser; StopOn: TPSPasToken): PIfRVariant;

    function ApplyAttribsToFunction(func: TPSProcedure): boolean;
    function ProcessFunction(AlwaysForward: Boolean; Att: TPSAttributes): Boolean;
    function ValidateParameters(BlockInfo: TPSBlockInfo; Params: TPSParameters; ParamTypes: TPSParametersDecl): boolean;

    function ReadParamDefault(aParser: TPSPascalParser; aDecl: TPSParametersDecl; aFirst: Longint;
      aReport: Boolean): Boolean;

    function IsVarInCompatible(ft1, ft2: TPSType): Boolean;
    { the script's Pointer, or a host's copy of it: a number of an address's size that takes nil }
    function IsScriptPointer(aType: TPSType): Boolean;
    function GetTypeNo(BlockInfo: TPSBlockInfo; p: TPSValue): TPSType;
    function DoVarBlock(proc: TPSInternalProcedure): Boolean;
    function DoTypeBlock(FParser: TPSPascalParser): Boolean;
    function ReadType(const Name: tbtString; FParser: TPSPascalParser; Silent : Boolean = False): TPSType;
    function ProcessLabel(Proc: TPSInternalProcedure): Boolean;
    function ProcessSub(BlockInfo: TPSBlockInfo): Boolean;
    function ProcessLabelForwards(Proc: TPSInternalProcedure): Boolean;

    procedure WriteDebugData(const s: tbtString);

    procedure Debug_SavePosition(ProcNo: Cardinal; Proc: TPSInternalProcedure);

    procedure Debug_WriteParams(ProcNo: Cardinal; Proc: TPSInternalProcedure);

    procedure Debug_WriteLine(BlockInfo: TPSBlockInfo);
    procedure Debug_WriteLine2(BlockInfo: TPSBlockInfo; IsProcExit: Boolean);

    function IsCompatibleType(p1, p2: TPSType; Cast: Boolean; aEnumAsInt: Boolean = False): Boolean;

    function IsDuplicate(const s: tbtString; const check: TPSDuplicCheck): Boolean;
    {$IFDEF PS_USESSUPPORT}
    function IsInLocalUnitList(s: tbtString): Boolean;
  {$ENDIF}

    function NewProc(const OriginalName, Name: tbtString): TPSInternalProcedure;

    function AddUsedFunction(var Proc: TPSInternalProcedure): Cardinal;

    function AddUsedFunction2(var Proc: TPSExternalProcedure): Cardinal;


    function CheckCompatProc(P: TPSType; ProcNo: Cardinal): Boolean;


    procedure ParserError(Parser: TObject; Kind: TPSParserErrorKind);

    function ReadTypeAddProcedure(const Name: tbtString; FParser: TPSPascalParser; Silent : Boolean = False): TPSType;

    function VarIsDuplicate(Proc: TPSInternalProcedure; const VarNames, s: tbtString): Boolean;

    function IsProcDuplicLabel(Proc: TPSInternalProcedure; const s: tbtString): Boolean;

    procedure CheckForUnusedVars(Func: TPSInternalProcedure);
    function ProcIsDuplic(Decl: TPSParametersDecl; const FunctionName, FunctionParamNames: tbtString; const s: tbtString; Func: TPSInternalProcedure; IsFunc: Boolean): Boolean;

    {$IFDEF DELPHI2010UP}
    function AddRecordWithRTTI(const Name: TbtString; const ATypeInfo: PTypeInfo): TPSType;
    // ARttiType is a TRttiType (typed as Pointer so the Rtti unit stays out
    // of the interface uses); unknown types are registered recursively
    function RttiTypeName(ARttiType: Pointer): TbtString;
    function RttiFieldTypeDecl(ARttiType: Pointer): TbtString;
    {$ENDIF}
   public
    function GetConstant(const Name: tbtString): TPSConstant;
    function GetVariable(const Name: tbtString): TPSVar;

    function UseExternalProc(const Name: tbtString): TPSParametersDecl;

    function FindProc(const aName: tbtString; AllowReg: Boolean = True): Cardinal;

    { the routine the compiler's own code calls under the name aName: one
      registered in the system scope, never a script's routine of that name }
    function FindSystemProc(const aName: tbtString): Cardinal;

    { aRegProc added to the script as one of its routines; its number there }
    function UseRegProc(aRegProc: TPSRegProc): Cardinal;

    { whether a script declaration of the name aName (upper case) is in sight
      in the routine aProc: System's names, not reserved words, give way to it }
    function NameIsDeclared(aProc: TPSInternalProcedure; const aName: tbtString): Boolean;

    function GetTypeCount: Longint;

    function GetType(I: Longint): TPSType;

    function GetVarCount: Longint;

    function GetVar(I: Longint): TPSVar;

    function GetProcCount: Longint;

    function GetProc(I: Longint): TPSProcedure;

    function GetConstCount: Longint;

    function GetConst(I: Longint): TPSConstant;

    function GetRegProcCount: Longint;

    function GetRegProc(I: Longint): TPSRegProc;

    function AddAttributeType: TPSAttributeType;
    function FindAttributeType(const Name: tbtString): TPSAttributeType;

    procedure AddToFreeList(Obj: TObject);

    property ID: Pointer read FID write FID;

    function MakeError(const Module: tbtString; E: TPSPascalCompilerErrorType; const
      Param: tbtString): TPSPascalCompilerMessage;

    function MakeWarning(const Module: tbtString; E: TPSPascalCompilerWarningType;
      const Param: tbtString): TPSPascalCompilerMessage;

    function MakeHint(const Module: tbtString; E: TPSPascalCompilerHintType;
      const Param: tbtString): TPSPascalCompilerMessage;

{$IFNDEF PS_NOINTERFACES}

    function AddInterface(InheritedFrom: TPSInterface; Guid: TGuid; const Name: tbtString): TPSInterface;

    function FindInterface(const Name: tbtString): TPSInterface;

{$ENDIF}
    function AddClass(InheritsFrom: TPSCompileTimeClass; aClass: TClass): TPSCompileTimeClass;

    function AddClassN(InheritsFrom: TPSCompileTimeClass; const aClass: tbtString): TPSCompileTimeClass;


    function FindClass(const aClass: tbtString): TPSCompileTimeClass;

    function AddFunction(const Header: tbtString; Silent : Boolean = False): TPSRegProc;

    function AddDelphiFunction(const Decl: tbtString): TPSRegProc;
    { a class property or class var of a type, which a script names TypeName.PropertyName, as in Delphi: read
      through the routine TYPENAME.PROPERTYNAME, a function without parameters, written through
      TYPENAME.PROPERTYNAME@, a procedure of one, (const Value: PropertyType); the host binds both with
      RegisterDelphiFunction. A static method is declared with AddDelphiFunction:
      'class function TPath.Combine(const A, B: string): string; static', the routine TPATH.COMBINE }
    procedure AddClassProperty(const TypeName, PropertyName, PropertyType: tbtString; PropAC: TPSPropType);
    { a property of a value of a type, a record's or a helper's (r.Width, s.Length), declared as the class
      property is: read through TYPENAME.PROPERTYNAME, written through TYPENAME.PROPERTYNAME@, both taking the
      value as Self, by reference, before their parameters. A method is declared with AddDelphiFunction:
      'function TRect.Width: Integer', 'function string.Trim: string', the routine TRECT.WIDTH of
      (var Self: TRect): Integer; the type must be registered, an alias stands for its original }
    procedure AddTypeProperty(const TypeName, PropertyName, PropertyType: tbtString; PropAC: TPSPropType);

    function AddType(const Name: tbtString; const BaseType: TPSBaseType): TPSType; overload;

    function AddType(const Name: TbtString; TypeInfo: PTypeInfo): TPSType; overload;
    function AddType(TypeInfo: PTypeInfo): TPSType; overload; {$ifdef INLINE_SUPPORT} inline; {$endif}

    function AddTypeS(const Name, Decl: tbtString): TPSType;

    function AddTypeCopy(const Name: tbtString; TypeNo: TPSType): TPSType;

    function AddTypeCopyN(const Name, FType: tbtString): TPSType;

    function AddConstant(const Name: tbtString; FType: TPSType): TPSConstant; overload;

    function AddConstantN(const Name, FType: tbtString): TPSConstant;

//    function AddConstant(const Name: tbtString; const Value ): TPSConstant; overload;
    function AddConstant(const Name: tbtString; const Value: Integer): TPSConstant; overload;
    {$IF CompilerVersion > 23}
    function AddConstant(const Name: tbtString; const Value: Cardinal): TPSConstant; overload;
    {$IFEND}
    {$IFNDEF PS_NOINT64}
    {$IF CompilerVersion > 23}
    function AddConstant(const Name: tbtString; const Value: Int64): TPSConstant; overload;
    {$IFEND}
    {$ENDIF PS_NOINT64}
    {$IFNDEF PS_NOUINT64}
    function AddConstant(const Name: tbtString; const Value: UInt64): TPSConstant; overload;
    {$ENDIF PS_NOUINT64}
    function AddConstant(const Name: tbtString; const Value: tbtAnsiString): TPSConstant; overload;
    function AddConstant(const Name: tbtString; const Value: AnsiChar): TPSConstant; overload;
    {$IFNDEF PS_NOWIDESTRING}
    function AddConstant(const Name: tbtString; const Value: WideChar): TPSConstant; overload;
    function AddConstant(const Name: tbtString; const Value: tbtwidestring): TPSConstant; overload;
    {$IF CompilerVersion >= 23}
    function AddConstant(const Name: tbtString; const Value: tbtunicodestring): TPSConstant; overload;
    {$IFEND}
    {$ENDIF PS_NOWIDESTRING}
    function AddConstant(const Name: tbtString; const Value: Double): TPSConstant; overload;
    {$IF not defined(FPC) or defined(FPC_HAS_TYPE_EXTENDED)} // on FPC for Win64 Extended is Double
    function AddConstant(const Name: tbtString; const Value: Extended): TPSConstant; overload;
    {$IFEND}
    {$IF CompilerVersion > 23}
    function AddConstant(const Name: tbtString; const Value: TDateTime): TPSConstant; overload;
    {$IFEND}

    function AddVariable(const Name: tbtString; FType: TPSType): TPSVar;

    function AddVariableN(const Name, FType: tbtString): TPSVar;

    function AddUsedVariable(const Name: tbtString; FType: TPSType): TPSVar;

    function AddUsedVariableN(const Name, FType: tbtString): TPSVar;

    function AddUsedPtrVariable(const Name: tbtString; FType: TPSType): TPSVar;

    function AddUsedPtrVariableN(const Name, FType: tbtString): TPSVar;

    function FindType(const Name: tbtString): TPSType;

    function MakeDecl(decl: TPSParametersDecl): tbtString;

    function Compile(const s: tbtString): Boolean;

    function GetOutput(var s: TbtAnsiString): Boolean;
  
    function GetDebugOutput(var s: tbtString): Boolean;

    procedure Clear;

    constructor Create;
  
    destructor Destroy; override;

    property MsgCount: Longint read GetMsgCount;
  
    property Msg[l: Longint]: TPSPascalCompilerMessage read GetMsg;

    property OnTranslateLineInfo: TPSOnTranslateLineInfoProc read FOnTranslateLineInfo write FOnTranslateLineInfo;

    property OnUses: TPSOnUses read FOnUses write FOnUses;
  
    property OnExportCheck: TPSOnExportCheck read FOnExportCheck write FOnExportCheck;
  
    property OnWriteLine: TPSOnWriteLineEvent read FOnWriteLine write FOnWriteLine;

    property OnWriteLine2: TPSOnWriteLine2Event read FOnWriteLine2 write FOnWriteLine2;

    property OnExternalProc: TPSOnExternalProc read FOnExternalProc write FOnExternalProc;
  
    property OnUseVariable: TPSOnUseVariable read FOnUseVariable write FOnUseVariable;

    property OnUseRegProc: TPSOnUseRegProc read FOnUseRegProc write FOnUseRegProc;

    property OnBeforeOutput: TPSOnNotify read FOnBeforeOutput write FOnBeforeOutput;

    property OnBeforeCleanup: TPSOnNotify read FOnBeforeCleanup write FOnBeforeCleanup;

    property OnFunctionStart: TPSOnFunction read FOnFunctionStart write FOnFunctionStart;

    property OnFunctionEnd: TPSOnFunction read FOnFunctionEnd write FOnFunctionEnd;

    property OnAddType: TPSOnAddType read FOnAddType write FOnAddType;

    property OnAddGlobalVar: TPSOnAddGlobalVar read FOnAddGlobalVar write FOnAddGlobalVar;

    property IsUnit: Boolean read FIsUnit;
  
    property AllowNoBegin: Boolean read FAllowNoBegin write FAllowNoBegin;
  
    property AllowUnit: Boolean read FAllowUnit write FAllowUnit;
  
    property AllowNoEnd: Boolean read FAllowNoEnd write FAllowNoEnd;

    property AllowDuplicateRegister : Boolean read FAllowDuplicateRegister write FAllowDuplicateRegister;

    property BooleanShortCircuit: Boolean read FBooleanShortCircuit write FBooleanShortCircuit;
    { an enumeration a host declares (AddTypeS) while it is set: its members are named only
      through the type, TE.x, as under Delphi's $SCOPEDENUMS ON; and its least size, as $Z.
      A script sets them with those directives }
    property ScopedEnums: Boolean read FScopedEnums write FScopedEnums;
    property MinEnumSize: Byte read FMinEnumSize write FMinEnumSize;
    {Let RegisterProperty raise when a property's type is not registered, instead of
     dropping the property, and RegisterMethod when it cannot parse the declaration.
     For checking a host's own registrations: enable it around those calls only, the
     hand-written import units rely on dropping (see RegisterProperty); the generated
     ones drop nothing}
    property StrictPropertyRegistration: Boolean read FStrictPropertyRegistration write FStrictPropertyRegistration;

    property UTF8Decode: Boolean read FUtf8Decode write FUtf8Decode;

    property AttributesOpenTokenID: TPSPasToken read FAttributesOpenTokenID write FAttributesOpenTokenID;

    property AttributesCloseTokenID: TPSPasToken read FAttributesCloseTokenID write FAttributesCloseTokenID;

    property OnAddFunction: TPSOnAddFunction read FOnAddFunction write FOnAddFunction;

    {$IF NOT Defined( PS_NOINT64 ) AND NOT Defined( PS_NOUINT64 )}
    property ExecIs64Bit: Boolean read FExecIs64Bit write FExecIs64Bit;
    {$IFEND} 

    {.$WARNINGS OFF}
    property UnitName: tbtString read FUnitName;
    {.$WARNINGS ON}
  end;
  TIFPSPascalCompiler = TPSPascalCompiler;

  TPSValue = class
  private
    FPos, FRow, FCol: Cardinal;
  public

    property Pos: Cardinal read FPos write FPos;

    property Row: Cardinal read FRow write FRow;

    property Col: Cardinal read FCol write FCol;

    procedure SetParserPos(P: TPSPascalParser);

  end;

  TPSParameter = class
  private
    FValue: TPSValue;
    FTempVar: TPSValue;
    FParamMode: TPSParameterMode;
    FExpectedType: TPSType;
  public

    property Val: TPSValue read FValue write FValue;

    property ExpectedType: TPSType read FExpectedType write FExpectedType;

    property TempVar: TPSValue read FTempVar write FTempVar;

    property ParamMode: TPSParameterMode read FParamMode write FParamMode;

    destructor Destroy; override;
  end;

  TPSParameters = class
  private
    FItems: TPSList;
    function GetCount: Cardinal;
    function GetItem(I: Longint): TPSParameter;
  public

    constructor Create;

    destructor Destroy; override;

    property Count: Cardinal read GetCount;

    property Item[I: Longint]: TPSParameter read GetItem; default;

    procedure Delete(I: Cardinal);

    function Add: TPSParameter;
  end;

  TPSSubItem = class
  private
    FType: TPSType;
  public

    property aType: TPSType read FType write FType;
  end;

  TPSSubNumber = class(TPSSubItem)
  private
    FSubNo: Cardinal;
  public

    property SubNo: Cardinal read FSubNo write FSubNo;
  end;

  TPSSubValue = class(TPSSubItem)
  private
    FSubNo: TPSValue;
  public

    property SubNo: TPSValue read FSubNo write FSubNo;

    destructor Destroy; override;
  end;

  TPSValueVar = class(TPSValue)
  private
    FRecItems: TPSList;
    function GetRecCount: Cardinal;
    function GetRecItem(I: Cardinal): TPSSubItem;
  public
    constructor Create;
    destructor Destroy; override;

    function RecAdd(Val: TPSSubItem): Cardinal;

    procedure RecDelete(I: Cardinal);

    property RecItem[I: Cardinal]: TPSSubItem read GetRecItem;

    property RecCount: Cardinal read GetRecCount;
  end;

  TPSValueGlobalVar = class(TPSValueVar)
  private
    FAddress: Cardinal;
  public

    property GlobalVarNo: Cardinal read FAddress write FAddress;
  end;


  TPSValueLocalVar = class(TPSValueVar)
  private
    FLocalVarNo: Longint;
  public

    property LocalVarNo: Longint read FLocalVarNo write FLocalVarNo;
  end;

  TPSValueParamVar = class(TPSValueVar)
  private
    FParamNo: Longint;
  public

    property ParamNo: Longint read FParamNo write FParamNo;
  end;

  TPSValueAllocatedStackVar = class(TPSValueLocalVar)
  private
    FProc: TPSInternalProcedure;
  public

    property Proc: TPSInternalProcedure read FProc write FProc;
    destructor Destroy; override;
  end;

  TPSValueData = class(TPSValue)
  private
    FData: PIfRVariant;
    { a real literal's text, '-' before it when negated, read exactly where
      the literal is put into a Currency; '' for any other value }
    FRealText: tbtString;
  public

    property Data: PIfRVariant read FData write FData;
    destructor Destroy; override;
  end;

  TPSValueReplace = class(TPSValue)
  private
    FPreWriteAllocated: Boolean;
    FFreeOldValue: Boolean;
    FFreeNewValue: Boolean;
    FOldValue: TPSValue;
    FNewValue: TPSValue;
    FReplaceTimes: Longint;
    FValuesAllocatedBeforeOutput: Boolean;
    FKeep: TPSValue;
  public

    { what was computed before these values, with stack registers of its own: registers go in reverse order }
    property Keep: TPSValue read FKeep write FKeep;

    property OldValue: TPSValue read FOldValue write FOldValue;

    property NewValue: TPSValue read FNewValue write FNewValue;
    {Should it free the old value when destroyed?}
    property FreeOldValue: Boolean read FFreeOldValue write FFreeOldValue;
    property FreeNewValue: Boolean read FFreeNewValue write FFreeNewValue;
    property PreWriteAllocated: Boolean read FPreWriteAllocated write FPreWriteAllocated;
    property ValuesAllocatedBeforeOutput: Boolean read FValuesAllocatedBeforeOutput write FValuesAllocatedBeforeOutput;

    property ReplaceTimes: Longint read FReplaceTimes write FReplaceTimes;

    constructor Create;
    destructor Destroy; override;
  end;


  TPSUnValueOp = class(TPSValue)
  private
    FVal1: TPSValue;
    FOperator: TPSUnOperatorType;
    FType: TPSType;
  public

    property Val1: TPSValue read FVal1 write FVal1;
    {The operator}
    property Operator: TPSUnOperatorType read FOperator write FOperator;

    property aType: TPSType read FType write FType;
    destructor Destroy; override;
  end;

  TPSBinValueOp = class(TPSValue)
  private
    FVal1,
    FVal2: TPSValue;
    FOperator: TPSBinOperatorType;
    FType: TPSType;
  public

    property Val1: TPSValue read FVal1 write FVal1;

    property Val2: TPSValue read FVal2 write FVal2;
    {The operator for this value}
    property Operator: TPSBinOperatorType read FOperator write FOperator;

    property aType: TPSType read FType write FType;

    destructor Destroy; override;
  end;

  TPSValueNil = class(TPSValue)
  end;

  TPSValueProcPtr = class(TPSValue)
  private
    FProcNo: Cardinal;
  public

    property ProcPtr: Cardinal read FProcNo write FProcNo;
  end;

  TPSValueProc = class(TPSValue)
  private
    FSelfPtr: TPSValue;
    FParameters: TPSParameters;
    FResultType: TPSType;
  public
    property ResultType: TPSType read FResultType write FResultType;

    property SelfPtr: TPSValue read FSelfPtr write FSelfPtr;

    property Parameters: TPSParameters read FParameters write FParameters;
    destructor Destroy; override;
  end;

  TPSValueProcNo = class(TPSValueProc)
  private
    FProcNo: Cardinal;
  public

    property ProcNo: Cardinal read FProcNo write FProcNo;
  end;

  TPSValueProcVal = class(TPSValueProc)
  private
    FProcNo: TPSValue;
  public

    property ProcNo: TPSValue read FProcNo write FProcNo;

    destructor Destroy; override;
  end;

  TPSValueArray = class(TPSValue)
  private
    FItems: TPSList;
    function GetCount: Cardinal;
    function GetItem(I: Cardinal): TPSValue;
  public
    function Add(Item: TPSValue): Cardinal;
    procedure Delete(I: Cardinal);
    property Item[I: Cardinal]: TPSValue read GetItem;
    property Count: Cardinal read GetCount;

    constructor Create;
    destructor Destroy; override;
  end;

  TPSDelphiClassItem = class;

  TPSCompileTimeClass = class
  private
    FInheritsFrom: TPSCompileTimeClass;
    FClass: TClass;
    FClassName: tbtString;
    FClassNameHash: Longint;
    FClassItems: TPSList;
    FDefaultProperty: Cardinal;
    FIsAbstract: Boolean;
    FCastProc,
    FNilProc: Cardinal;
    FType: TPSType;

    FOwner: TPSPascalCompiler;
    function GetCount: Longint;
    function GetItem(i: Longint): TPSDelphiClassItem;
  public

    property aType: TPSType read FType;

    property Items[i: Longint]: TPSDelphiClassItem read GetItem;

    property Count: Longint read GetCount;

    property IsAbstract: Boolean read FIsAbstract write FIsAbstract;


    property ClassInheritsFrom: TPSCompileTimeClass read FInheritsFrom write FInheritsFrom;

    { ImportName: what the run time registers an overload by (RegisterMethod or
      RegisterConstructor of TPSRuntimeClass), in upper case }
    function RegisterMethod(const Decl: tbtString; const ImportName: tbtString = ''): Boolean;

    procedure RegisterProperty(const PropertyName, PropertyType: tbtString; PropAC: TPSPropType);

    procedure RegisterPublishedProperties;

    function RegisterPublishedProperty(const Name: tbtString): Boolean;

    procedure SetDefaultPropery(const Name: tbtString);

    constructor Create(ClassName: tbtString; aOwner: TPSPascalCompiler; aType: TPSType);

    class function CreateC(FClass: TClass; aOwner: TPSPascalCompiler; aType: TPSType): TPSCompileTimeClass;


    destructor Destroy; override;


    function IsCompatibleWith(aType: TPSType): Boolean;

    function SetNil(var ProcNo: Cardinal): Boolean;

    function CastToType(IntoType: TPSType; var ProcNo: Cardinal): Boolean;


    function Property_Find(const Name: tbtString; var Index: TPSDelphiClassItem): Boolean;

    function Property_Get(Index: TPSDelphiClassItem; var ProcNo: Cardinal): Boolean;

    function Property_Set(Index: TPSDelphiClassItem; var ProcNo: Cardinal): Boolean;

    function Property_MakeHeader(Index: TPSDelphiClassItem): TPSParametersDecl;


    function Func_Find(const Name: tbtString; var Index: TPSDelphiClassItem): Boolean;

    function Func_Call(Index: TPSDelphiClassItem; var ProcNo: Cardinal): Boolean;


    function ClassFunc_Find(const Name: tbtString; var Index: IPointer): Boolean;

    function ClassFunc_Call(Index: IPointer; var ProcNo: Cardinal): Boolean;
  end;

  TPSDelphiClassItem = class
  private
    FOwner: TPSCompileTimeClass;
    FOrgName: tbtString;
    FName: tbtString;
    FNameHash: Longint;
    FDecl: TPSParametersDecl;
    procedure SetName(const s: tbtString);
  public

    constructor Create(Owner: TPSCompileTimeClass);

    destructor Destroy; override;

    property Decl: TPSParametersDecl read FDecl;

    property Name: tbtString read FName;

    property OrgName: tbtString read FOrgName write SetName;

    property NameHash: Longint read FNameHash;

    property Owner: TPSCompileTimeClass read FOwner;
  end;

  TPSDelphiClassItemMethod = class(TPSDelphiClassItem)
  private
    FMethodNo: Cardinal;
    FImportName: tbtString;
    function GetImportName: tbtString;
  public

    property MethodNo: Cardinal read FMethodNo write FMethodNo;

    { the name the run time binds the method by: Name, or for an overload after
      the first one of its class Name$n, unless the host gives another }
    property ImportName: tbtString read GetImportName write FImportName;
  end;

  TPSDelphiClassItemProperty = class(TPSDelphiClassItem)
  private
    FReadProcNo: Cardinal;
    FWriteProcNo: Cardinal;
    FAccessType: TPSPropType;
  public

    property AccessType: TPSPropType read FAccessType write FAccessType;

    property ReadProcNo: Cardinal read FReadProcNo write FReadProcNo;

    property WriteProcNo: Cardinal read FWriteProcNo write FWriteProcNo;
  end;


  TPSDelphiClassItemConstructor = class(TPSDelphiClassItemMethod)
  end;

{$IFNDEF PS_NOINTERFACES}

  TPSInterfaceMethod = class;

  TPSInterface = class
  private
    FOwner: TPSPascalCompiler;
    FType: TPSType;
    FInheritedFrom: TPSInterface;
    FGuid: TGuid;
    FCastProc,
    FNilProc: Cardinal;
    FItems: TPSList;
    FName: tbtString;
    FNameHash: Longint;
    procedure SetInheritedFrom(p: TPSInterface);
  public

    constructor Create(Owner: TPSPascalCompiler; InheritedFrom: TPSInterface; Guid: TGuid; const Name: tbtString; aType: TPSType);

    destructor Destroy; override;

    property aType: TPSType read FType;

    property InheritedFrom: TPSInterface read FInheritedFrom write SetInheritedFrom;

    property Guid: TGuid read FGuid write FGuid;

    property Name: tbtString read FName write FName;

    property NameHash: Longint read FNameHash;


    function RegisterMethod(const Declaration: tbtString; const cc: TPSCallingConvention): Boolean;

    function RegisterMethodEx(const Declaration: tbtString; {const} cc: TPSCallingConvention; const CustomParser: TPSPascalParser): Boolean;

    procedure RegisterDummyMethod;

    function IsCompatibleWith(aType: TPSType): Boolean;

    function SetNil(var ProcNo: Cardinal): Boolean;

    function CastToType(IntoType: TPSType; var ProcNo: Cardinal): Boolean;

    function Func_Find(const Name: tbtString; var Index: TPSInterfaceMethod): Boolean;

    function Func_Call(Index: TPSInterfaceMethod; var ProcNo: Cardinal): Boolean;
  end;


  TPSInterfaceMethod = class
  private
    FName: tbtString;
    FDecl: TPSParametersDecl;
    FNameHash: Longint;
    FCC: TPSCallingConvention;
    FScriptProcNo: Cardinal;
    FOrgName: tbtString;
    FOwner: TPSInterface;
    FOffsetCache: Cardinal;
    function GetAbsoluteProcOffset: Cardinal;
  public

    property AbsoluteProcOffset: Cardinal read GetAbsoluteProcOffset;

    property ScriptProcNo: Cardinal read FScriptProcNo;

    property OrgName: tbtString read FOrgName;

    property Name: tbtString read FName;

    property NameHash: Longint read FNameHash;

    property Decl: TPSParametersDecl read FDecl;

    property CC: TPSCallingConvention read FCC;


    constructor Create(Owner: TPSInterface);

    destructor Destroy; override;
  end;
{$ENDIF}


  TPSExternalClass = class
  protected

    SE: TPSPascalCompiler;

    FTypeNo: TPSType;
  public

    function SelfType: TPSType; virtual;
  
    constructor Create(Se: TPSPascalCompiler; TypeNo: TPSType);

    function ClassFunc_Find(const Name: tbtString; var Index: Cardinal): Boolean; virtual;
  
    function ClassFunc_Call(Index: Cardinal; var ProcNo: Cardinal): Boolean; virtual;

    function Func_Find(const Name: tbtString; var Index: Cardinal): Boolean; virtual;

    function Func_Call(Index: Cardinal; var ProcNo: Cardinal): Boolean; virtual;

    function IsCompatibleWith(Cl: TPSExternalClass): Boolean; virtual;

    function SetNil(var ProcNo: Cardinal): Boolean; virtual;

    function CastToType(IntoType: TPSType; var ProcNo: Cardinal): Boolean; virtual;

    function CompareClass(OtherTypeNo: TPSType; var ProcNo: Cardinal): Boolean; virtual;
  end;


function ExportCheck(Sender: TPSPascalCompiler; Proc: TPSInternalProcedure;
  Types: array of TPSBaseType; Modes: array of TPSParameterMode): Boolean;


procedure SetVarExportName(P: TPSVar; const ExpName: tbtString);

function AddImportedClassVariable(Sender: TPSPascalCompiler; const VarName, VarType: tbtString): Boolean;

const
  {Invalid value, this is returned by most functions of pascal script that return a cardinal, when they fail}
  InvalidVal = Cardinal(-1);

type
  TIFPSCompileTimeClass = TPSCompileTimeClass;
  TIFPSInternalProcedure = TPSInternalProcedure;
  TIFPSPascalCompilerError = TPSPascalCompilerError;

  TPMFuncType = (mftProc
  , mftConstructor
  , mftStatic { class function TPath.Combine(...); static, a host's declaration }
  );


function PS_mi2s(i: Cardinal): tbtString;
function PS_mi2d(i: Cardinal): TbtAnsiString; // PS_mi2s for binary (byte string) buffers

function ParseMethod(Owner: TPSPascalCompiler; const FClassName: tbtString; Decl: tbtString; var OrgName: tbtString; DestDecl: TPSParametersDecl; var Func: TPMFuncType): Boolean;
function ParseMethodEx(Owner: TPSPascalCompiler; const FClassName: tbtString; Decl: tbtString; var OrgName: tbtString; DestDecl: TPSParametersDecl; var Func: TPMFuncType; CustomParser: TPSPascalParser): Boolean;
function ParseMethodExCC(Owner: TPSPascalCompiler; const FClassName: TbtString; Decl: TbtString; var OrgName: TbtString; DestDecl: TPSParametersDecl; var Func: TPMFuncType; CustomParser: TPSPascalParser; var CC: TPSCallingConvention): Boolean;

function DeclToBits(const Decl: TPSParametersDecl): tbtString;

function NewVariant(FType: TPSType): PIfRVariant;
function GetString(Src: PIfRVariant; var s: Boolean): tbtString;
procedure DisposeVariant(p: PIfRVariant);

implementation

uses
  {$if defined(DELPHI5) or (defined(FPC) and defined(PS_FPC_HAS_COM))}
  ComObj,
  {$ifend}
  {$IF (NOT DEFINED (NEXTGEN)) AND (NOT DEFINED (MACOS)) AND DEFINED(DELPHI17UP)} // DELPHI17UP == DELPHIXE4UP
  {$DEFINE _ANSISTRINGS_}
  AnsiStrings,
  {$IFEND}
//  {$IFDEF DELPHI2010UP}Generics.Collections,{$ENDIF}
  {$IF Defined( DELPHI2010UP ) OR Defined( FPC )}Rtti,{$IFEND}
  Classes;

{$if Defined( DELPHI3UP ) or Defined( FPC )}
resourceString
{$ELSE}
const
{$IFEND}
  RPS_OnUseEventOnly = 'This function can only be called from within the OnUses event';
  RPS_UnableToRegisterFunction = 'Unable to register function %s';
  RPS_UnableToRegisterConst = 'Unable to register constant %s';
  RPS_InvalidTypeForVar = 'Invalid type for variable %s';
  RPS_InvalidType = 'Invalid Type';
  RPS_UnableToRegisterType = 'Unable to register type %s';
  RPS_RecordFieldNoRTTI = 'Record %s: field %s has an anonymous type without RTTI (declare and use a named type)';
  RPS_UnknownInterface = 'Unknown interface: %s';
  RPS_ConstantValueMismatch = 'Constant Value Type Mismatch';
  RPS_ConstantValueNotAssigned = 'Constant Value is not assigned';

  RPS_Error = 'Error';
  RPS_UnknownIdentifier = 'Unknown identifier ''%s''';
  RPS_IdentifierExpected = 'Identifier expected';
  RPS_CommentError = 'Comment error';
  RPS_StringError = 'String error';
  RPS_CharError = 'Char error';
  RPS_SyntaxError = 'Syntax error';
  RPS_EOF = 'Unexpected end of file';
  RPS_SemiColonExpected = 'Semicolon ('';'') expected';
  RPS_BeginExpected = '''BEGIN'' expected';
  RPS_PeriodExpected = 'period (''.'') expected';
  RPS_DuplicateIdent = 'Duplicate identifier ''%s''';
  RPS_ColonExpected = 'colon ('':'') expected';
  RPS_UnknownType = 'Unknown type ''%s''';
  RPS_CloseRoundExpected = 'Closing parenthesis expected';
  RPS_TypeMismatch = 'Type mismatch';
  RPS_InternalError = 'Internal error (%s)';
  RPS_AssignmentExpected = 'Assignment expected';
  RPS_ThenExpected = '''THEN'' expected';
  RPS_DoExpected = '''DO'' expected';
  RPS_NoResult = 'No result';
  RPS_OpenRoundExpected = 'opening parenthesis (''('')expected';
  RPS_CommaExpected = 'comma ('','') expected';
  RPS_ToExpected = '''TO'' expected';
  RPS_IsExpected = 'is (''='') expected';
  RPS_OfExpected = '''OF'' expected';
  RPS_CloseBlockExpected = 'Closing square bracket ('']'') expected';
  RPS_VariableExpected = 'Variable Expected';
  RPS_StringExpected = 'String Expected';
  RPS_EndExpected = '''END'' expected';
  RPS_UnSetLabel = 'Label ''%s'' not set';
  RPS_NotInLoop = 'Not in a loop';
  RPS_InvalidJump = 'Invalid jump';
  RPS_OpenBlockExpected = 'Opening square brackets (''['') expected';
  RPS_WriteOnlyProperty = 'Write-only property';
  RPS_ReadOnlyProperty = 'Read-only property';
  RPS_ClassTypeExpected = 'Class type expected';
  RPS_DivideByZero = 'Divide by Zero';
  RPS_MathError = 'Math Error';
  RPS_IntegerConstantTooLarge = 'Integer constant too large';
  RPS_ConstantOverflow = 'Overflow in conversion or arithmetic operation';
  RPS_UnsatisfiedForward = 'Unsatisfied Forward %s';
  RPS_ForwardParameterMismatch = 'Forward Parameter Mismatch';
  RPS_InvalidNumberOfParameter = 'Invalid number of parameters';
  RPS_UnknownError = 'Unknown error';
  {$IFDEF PS_USESSUPPORT}
  RPS_NotAllowed = '%s is not allowed at this position';
  RPS_UnitNotFound = 'Unit ''%s'' not found or contains errors';
  RPS_CrossReference = 'Cross-Reference error of ''%s''';
  {$ENDIF}
  RPS_UnClosedAttributes = 'Attributes not closed';

  RPS_Hint = 'Hint';
  RPS_VariableNotUsed = 'Variable ''%s'' never used';
  RPS_FunctionNotUsed = 'Function ''%s'' never used';
  RPS_UnknownHint = 'Unknown hint';


  RPS_Warning = 'Warning';
  RPS_CalculationAlwaysEvaluatesTo = 'Calculation always evaluates to %s';
  RPS_IsNotNeeded =  '%s is not needed';
  RPS_AbstractClass = 'Abstract Class Construction';
  RPS_UnknownWarning = 'Unknown warning';

  RPS_UnableToRegister = 'Unable to register %s';

  RPS_NotArrayProperty = 'Not an array property : ''%s''';
  RPS_NotProperty = 'Not a property : ''%s''';
  RPS_UnknownProperty = 'Unknown Property : ''%s''';

{ The byte a declaration holds for a parameter: #1 var or out, #2 const
  (since bytecode build 24: a const record or Variant goes by reference
  where a value one is pushed whole), #0 by value }
function ParamModeBit(aParam: TPSParameterDecl): tbtChar;
begin
  if aParam.Mode <> pmIn then
    Result := #1
  else if aParam.IsConst then
    Result := #2
  else
    Result := #0;
end;

function DeclToBits(const Decl: TPSParametersDecl): tbtString;
var
  i: longint;
begin
  Result := '';
  if Decl.Result = nil then
  begin
    Result := Result + #0;
  end else
    Result := Result + #1;
  for i := 0 to Decl.ParamCount -1 do
  begin
    Result := Result + ParamModeBit(Decl.Params[i]);
  end;
end;


{$IFDEF FPC}
{ Bytes go onto a string holding binary by length and index.  Joined to an AnsiChar or a constant,
  which carries the compile host's code page, the string would go through UTF-16 under a UTF-8
  run-time page, and a byte that is not valid UTF-8 would not come back. }
procedure _PSAppendByte(var aData: tbtString; aByte: Byte);
var
  lLen: Longint;
begin
  lLen := Length(aData);
  SetLength(aData, lLen + 1);
  aData[lLen + 1] := tbtChar(aByte);
end;

procedure _PSAppendBytes(var aData: tbtString; const aBytes: tbtString);
var
  lLen: Longint;
begin
  lLen := Length(aData);
  SetLength(aData, lLen + Length(aBytes));
  if aBytes <> '' then
    Move(aBytes[1], aData[lLen + 1], Length(aBytes) * SizeOf(tbtChar));
end;

{ the bytecode buffers (FOutput, Proc.FData) are byte strings in this tree, whatever tbtString is }
procedure _PSAppendByteA(var aData: TbtAnsiString; aByte: Byte);
var
  lLen: Longint;
begin
  lLen := Length(aData);
  SetLength(aData, lLen + 1);
  aData[lLen + 1] := TbtAnsiChar(aByte);
end;
{$ENDIF}

procedure BlockWriteByte(BlockInfo: TPSBlockInfo; b: Byte);
begin
  {$IFDEF FPC}
  _PSAppendByteA(BlockInfo.Proc.FData, b);
  {$ELSE}
  BlockInfo.Proc.Data := BlockInfo.Proc.Data + TbtAnsiChar(b);
  {$ENDIF}
end;

procedure BlockWriteData(BlockInfo: TPSBlockInfo; const Data; Len: Longint);
begin
  SetLength(BlockInfo.Proc.FData, Length(BlockInfo.Proc.FData) + Len);
  Move(Data, BlockInfo.Proc.FData[Length(BlockInfo.Proc.FData) - Len + 1], Len);
end;

procedure BlockWriteLong(BlockInfo: TPSBlockInfo; l: Cardinal);
begin
  BlockWriteData(BlockInfo, l, 4);
end;

function BlockWriteVariant(BlockInfo: TPSBlockInfo; p: PIfRVariant{$IFNDEF PS_NOINT64}; const ExecIs64Bit: Boolean{$ENDIF}): Boolean;
var
  du8: tbtu8;
  du16: tbtu16;
//  du32: tbtu32;  
  {$IF NOT Defined( PS_NOINT64 ) AND NOT Defined( PS_NOUINT64 ) }
  {$IFDEF CPU64_and_TExtended80Rec_present}
  TempReallyExtended: TExtended80Rec;
  {$ENDIF}
  {$IFDEF CPUX64}
  TempDouble: Double;
  {$ENDIF}
  {$IFEND}
begin
  Result := True;

  BlockWriteLong(BlockInfo, p^.FType.FinalTypeNo);
  case p.FType.BaseType of
  btType: BlockWriteData(BlockInfo, p^.ttype.FinalTypeno, 4);
  {$IFNDEF PS_NOWIDESTRING}
  btWideString:
    begin
      BlockWriteLong(BlockInfo, Length(tbtWideString(p^.twidestring)));
      if Length(tbtWideString(p^.twidestring)) > 0 then
        BlockWriteData(BlockInfo, tbtwidestring(p^.twidestring)[1], 2*Length(tbtWideString(p^.twidestring)));
    end;
  btUnicodeString:
    begin
      BlockWriteLong(BlockInfo, Length(tbtUnicodeString(p^.tunistring)));
      if Length(tbtUnicodeString(p^.tunistring)) > 0 then
        BlockWriteData(BlockInfo, tbtUnicodeString(p^.tunistring)[1], 2*Length(tbtUnicodeString(p^.tunistring)));
    end;
  btWideChar: BlockWriteData(BlockInfo, p^.twidechar, 2);
  {$ENDIF}
  btSingle: BlockWriteData(BlockInfo, p^.tsingle, sizeof(tbtSingle));
  btDouble: BlockWriteData(BlockInfo, p^.tdouble, sizeof(tbtDouble));
  btExtended:
    begin
      {$IF NOT Defined( PS_NOINT64 ) AND NOT Defined( PS_NOUINT64 )}
      if ExecIs64Bit then begin
        {$IFDEF CPUX64}
        { On 64-bit Exec, Extended is an alias for Double, so write a Double
          instead -- on Windows: Free Pascal on x86_64 Linux keeps the 10 bytes
          of the x87, which its run time reads }
        if SizeOf(tbtExtended) <> SizeOf(tbtDouble) then
          BlockWriteData(BlockInfo, p^.textended, sizeof(tbtExtended))
        else
        begin
          TempDouble := p^.textended;
          BlockWriteData(BlockInfo, TempDouble, sizeof(tbtDouble));
        end;
        {$ELSE}
        BlockWriteData(BlockInfo, p^.textended, sizeof(tbtExtended));
        {$ENDIF}
      end else begin
        {$IFDEF CPU64_and_TExtended80Rec_present}
        { On 32-bit Exec, Extended is not an alias for Double, so write a real Extended instead, using TExtended80Rec }
        TempReallyExtended := TExtended80Rec(p^.textended);
        BlockWriteData(BlockInfo, TempReallyExtended, sizeof(TExtended80Rec));
        {$ELSE}
        {$IFDEF CPUX64}
          Result := False; { 64-bit compiler cannot write 10 byte Extended for 32-bit exec without having TExtended80Rec }
        {$ELSE}
          BlockWriteData(BlockInfo, p^.textended, sizeof(tbtExtended));
        {$ENDIF}
        {$ENDIF}
      end;
      {$ELSE}
      BlockWriteData(BlockInfo, p^.textended, sizeof(tbtExtended));
      {$IFEND}
    end;
  btCurrency: BlockWriteData(BlockInfo, p^.tcurrency, sizeof(tbtCurrency));
  btChar: BlockWriteData(BlockInfo, p^.tchar, SizeOf(TbtChar));
  btAnsiChar: BlockWriteData(BlockInfo, p^.tchar, 1);
  btSet:
    begin
      BlockWriteData(BlockInfo, tbtString(p^.tstring)[1], Length(tbtString(p^.tstring)));
    end;
  btString:
    begin
      BlockWriteLong(BlockInfo, Length(tbtString(p^.tstring)));
      if Length(tbtString(p^.tstring)) > 0 then
        BlockWriteData(BlockInfo, tbtString(p^.tstring)[1], Length(tbtString(p^.tstring))*SizeOf(TbtChar));
    end;
  btAnsiString:
    begin
      BlockWriteLong(BlockInfo, Length(TbtAnsiString(p^.tstring)));
      if Length(TbtAnsiString(p^.tstring)) > 0 then
        BlockWriteData(BlockInfo, TbtAnsiString(p^.tstring)[1], Length(TbtAnsiString(p^.tstring)));
    end;
  { a host's constant of a P-char has no text it could be given: nil, which the
    run time reads as the empty text }
  btPChar, btPAnsiChar{$IFNDEF PS_NOWIDESTRING}, btPWideChar{$ENDIF}: BlockWriteLong(BlockInfo, 0);
     btenum:
       { its low bytes, in the size of its type }
       BlockWriteData(BlockInfo, p^.tu32, TPSEnumType(p^.FType).OrdSize);

  bts8,btu8: BlockWriteData(BlockInfo, p^.tu8, SizeOf(tbtu8));
  bts16,btu16: BlockWriteData(BlockInfo, p^.tu16, SizeOf(tbtu16));
  bts32,btu32,btProcPtr: BlockWriteData(BlockInfo, p^.tu32, SizeOf(tbtu32));
  {$IFNDEF PS_NOINT64}
  bts64: BlockWriteData(BlockInfo, p^.ts64, SizeOf(tbts64));
  btU64: BlockWriteData(BlockInfo, p^.tu64, SizeOf(tbtu64));
  {$ENDIF}
  {$IFDEF DEBUG_INT3}
  else
      asm int 3; end;
  {$ENDIF DEBUG_INT3}
  end;
end;



function ExportCheck(Sender: TPSPascalCompiler; Proc: TPSInternalProcedure; Types: array of TPSBaseType; Modes: array of TPSParameterMode): Boolean;
var
  i: Longint;
  ttype: TPSType;
begin
  if High(Types) <> High(Modes)+1 then
  begin
    Result := False;
    exit;
  end;
  if High(Types) <> Proc.Decl.ParamCount then
  begin
    Result := False;
    exit;
  end;
  TType := Proc.Decl.Result;
  if TType = nil then
  begin
    if Types[0] <> btReturnAddress then
    begin
      Result := False;
      exit;
    end;
  end else
  begin
    if TType.BaseType <> Types[0] then
    begin
      Result := False;
      exit;
    end;
  end;
  for i := 0 to High(Modes) do
  begin
    TType := Proc.Decl.Params[i].aType;
    if Modes[i] <> Proc.Decl.Params[i].Mode then
    begin
      Result := False;
      exit;
    end;
    if TType.BaseType <> Types[i+1] then
    begin
      Result := False;
      exit;
    end;
  end;
  Result := True;
end;

procedure SetVarExportName(P: TPSVar; const ExpName: tbtString);
begin
  if p <> nil then
    p.exportname := ExpName;
end;

function FindAndAddType(Owner: TPSPascalCompiler; const Name, Decl: tbtString): TPSType;
var
  tt: TPSType;
begin
  Result := Owner.FindType(Name);
  if Result = nil then
  begin
    tt := Owner.AddTypeS(Name, Decl);
    Result := tt;
  end;
end;

function ParseMethod(Owner: TPSPascalCompiler; const FClassName: tbtString; Decl: tbtString; var OrgName: tbtString; DestDecl: TPSParametersDecl; var Func: TPMFuncType): Boolean;
begin
  Result := ParseMethodEx(Owner, FClassName, Decl, OrgName, DestDecl, Func, nil);
end;

function _NameInList(const aName, aList: tbtString): Boolean; forward;

{ Whether the upper-case parameter name aName is one of aNames, the names
  before it in its group, or names a parameter aDecl already holds }
function _ParamRepeated(aDecl  : TPSParametersDecl;
                  const aName  : tbtString;
                  const aNames : tbtString)
                               : Boolean;
var
  lIdx : Longint;
begin
  Result := True;
  if _NameInList(aName, aNames) then
    Exit;
  for lIdx := 0 to Pred(aDecl.ParamCount) do
    if FastUppercase(aDecl.Params[lIdx].OrgName) = aName then
      Exit;
  Result := False;
end;

function ParseMethodEx(Owner: TPSPascalCompiler; const FClassName: TbtString; Decl: TbtString; var OrgName: TbtString; DestDecl: TPSParametersDecl; var Func: TPMFuncType; CustomParser: TPSPascalParser): Boolean;
var CC: TPSCallingConvention;
begin
  Result := ParseMethodExCC(Owner, FClassName, Decl, OrgName, DestDecl, Func, CustomParser, CC);
end;

function ParseMethodExCC(Owner: TPSPascalCompiler; const FClassName: tbtString; Decl: TbtString; var OrgName: TbtString; DestDecl: TPSParametersDecl; var Func: TPMFuncType; CustomParser: TPSPascalParser; var CC: TPSCallingConvention): Boolean;
var
  Parser: TPSPascalParser;
  FuncType: Byte;
  VNames: tbtString;
  modifier: TPSParameterMode;
  lConst: Boolean;
  VCType: TPSType;
  ERow, EPos, ECol: Integer;
  AParserState: TPSPascalParserStateData;
  lFirstParam: Longint;
  lClass, lStatic: Boolean;

  function IsWord(const aWord: tbtString): Boolean;
  begin
    Result := {$if SizeOf(TbtChar) = 1}{$IFDEF _ANSISTRINGS_}AnsiStrings.{$ENDIF}{$ifend}
      SameText(Parser.OriginalToken, aWord);
  end;

begin
  Result := False;
  if CustomParser = nil then begin
    Parser := TPSPascalParser.Create;
    Parser.SetText(Decl);
  end else
    Parser := CustomParser;
  { a static member of a type, a host's declaration only: class function TPath.Combine(...): string; static
    is the routine TPATH.COMBINE }
  lClass := (Parser.CurrTokenId = CSTII_Class) and (CustomParser = nil) and (FClassName = '');
  lStatic := False;
  if lClass then
    Parser.Next;
  if Parser.CurrTokenId = CSTII_Function then
    FuncType:= 0
  else if Parser.CurrTokenId = CSTII_Procedure then
    FuncType := 1
  else if (Parser.CurrTokenId = CSTII_Constructor) and (FClassName <> '') then
    FuncType := 2
  else
  begin
    if Parser <> CustomParser then
      Parser.Free;
    exit;
  end;
  Parser.Next;
  if Parser.CurrTokenId <> CSTI_Identifier then
  begin
    if Parser <> CustomParser then
      Parser.Free
    else
      Owner.MakeError('', ecIdentifierExpected, '');
    exit;
  end; {if}
  OrgName := Parser.OriginalToken;
  Parser.Next;
  { a member of a type, a host's declaration only: function TRect.Width takes the value as Self }
  if (Parser.CurrTokenId = CSTI_Period) and (CustomParser = nil) and (FClassName = '') then
  begin
    Parser.Next;
    if Parser.CurrTokenId <> CSTI_Identifier then
    begin
      Parser.Free;
      Exit;
    end;
    OrgName := OrgName + '.' + Parser.OriginalToken;
    Parser.Next;
  end else if lClass then
  begin
    Parser.Free;
    Exit;
  end;
  if Parser.CurrTokenId = CSTI_OpenRound then
  begin
    Parser.Next;
    if Parser.CurrTokenId <> CSTI_CloseRound then
    begin
      while True do
      begin
        lConst := False;
        if Parser.CurrTokenId = CSTII_Const then
        begin
          modifier := pmIn;
          lConst := True;
          Parser.Next;
        end
        else
        if Parser.CurrTokenId = CSTII_Var then
        begin
          modifier := pmInOut;
          Parser.Next;
        end
        else
        if Parser.CurrTokenId = CSTII_Out then
        begin
          modifier := pmOut;
          Parser.Next;
        end
        else
          modifier := pmIn;
        if Parser.CurrTokenId <> CSTI_Identifier then
        begin
          if Parser <> CustomParser then
            Parser.Free
          else
            Owner.MakeError('', ecIdentifierExpected, '');
          exit;
        end;
        EPos:=Parser.CurrTokenPos;
        ERow:=Parser.Row;
        ECol:=Parser.Col;

        if _ParamRepeated(DestDecl, Parser.GetToken, '') then
        begin
          if Parser <> CustomParser then
            Parser.Free
          else
            Owner.MakeError('', ecDuplicateIdentifier, Parser.OriginalToken);
          Result := False;
          exit;
        end;
        VNames := Parser.OriginalToken + '|';
        Parser.Next;
        while Parser.CurrTokenId = CSTI_Comma do
        begin
          Parser.Next;
          if Parser.CurrTokenId <> CSTI_Identifier then
          begin
            if Parser <> CustomParser then
              Parser.Free
            else
              Owner.MakeError('', ecIdentifierExpected, '');
            exit;
          end;
          if _ParamRepeated(DestDecl, Parser.GetToken, VNames) then
          begin
            if Parser <> CustomParser then
              Parser.Free
            else
              Owner.MakeError('', ecDuplicateIdentifier, Parser.OriginalToken);
            Result := False;
            exit;
          end;
          VNames := VNames + Parser.OriginalToken + '|';
          Parser.Next;
        end;
        if Parser.CurrTokenId <> CSTI_Colon then
        begin
          if Parser <> CustomParser then
            Parser.Free
          else
            Owner.MakeError('', ecColonExpected, '');
          exit;
        end;
        Parser.Next;
        if Parser.CurrTokenID = CSTII_Array then
        begin
          Parser.nExt;
          if Parser.CurrTokenId <> CSTII_Of then
          begin
            if Parser <> CustomParser then
              Parser.Free
            else
              Owner.MakeError('', ecOfExpected, '');
            exit;
          end;
          Parser.Next;
          if Parser.CurrTokenId = CSTII_Const then
          begin
            VCType := FindAndAddType(Owner, '!OPENARRAYOFCONST', 'array of ___Pointer')
          end
          else begin
            VCType := Owner.GetTypeCopyLink(Owner.FindType(Parser.GetToken));
            if VCType = nil then
            begin
              if Parser <> CustomParser then
                Parser.Free
              else
                Owner.MakeError('', ecUnknownType, Parser.GetToken);
              exit;
            end;
            { a script's Pointer is a number of an address's size to the case below: its open array is one of
              Pointer, which takes the script's pointers as Delphi's does (an array of Cardinal took none) }
            if Owner.IsScriptPointer(VCType) then
              VCType := FindAndAddType(Owner, '!OPENARRAYOFPOINTER', 'array of Pointer')
            else
            case VCType.BaseType of
              btU8: VCType := FindAndAddType(Owner, '!OPENARRAYOFU8', 'array of Byte');
              btS8: VCType := FindAndAddType(Owner, '!OPENARRAYOFS8', 'array of ShortInt');
              btU16: VCType := FindAndAddType(Owner, '!OPENARRAYOFU16', 'array of Word');
              btS16: VCType := FindAndAddType(Owner, '!OPENARRAYOFS16', 'array of SmallInt');
              btU32: VCType := FindAndAddType(Owner, '!OPENARRAYOFU32', 'array of Cardinal');
              btS32: VCType := FindAndAddType(Owner, '!OPENARRAYOFS32', 'array of LongInt');
              btSingle: VCType := FindAndAddType(Owner, '!OPENARRAYOFSINGLE', 'array of Single');
              btDouble: VCType := FindAndAddType(Owner, '!OPENARRAYOFDOUBLE', 'array of Double');
              btExtended: VCType := FindAndAddType(Owner, '!OPENARRAYOFEXTENDED', 'array of Extended');
              btString:
                if TypeInfo(tbtString) = TypeInfo(AnsiString) then
                  VCType := FindAndAddType(Owner, '!OPENARRAYOFSTRING', 'array of AnsiString')
                else
                  VCType := FindAndAddType(Owner, '!OPENARRAYOFSTRING', 'array of string');
              btPChar: VCType := FindAndAddType(Owner, '!OPENARRAYOFPCHAR', {$IFDEF PS_NATIVESTRINGS}'array of PChar'{$ELSE}'array of PAnsiChar'{$ENDIF});
              btAnsiChar: VCType := FindAndAddType(Owner, '!OPENARRAYOFANSICHAR', 'array of AnsiChar');
              btAnsiString: VCType := FindAndAddType(Owner, '!OPENARRAYOFANSISTRING', 'array of AnsiString');
              btPAnsiChar: VCType := FindAndAddType(Owner, '!OPENARRAYOFPANSICHAR', 'array of PAnsiChar');
              {$IFNDEF PS_NOWIDESTRING}
              btPWideChar: VCType := FindAndAddType(Owner, '!OPENARRAYOFPWIDECHAR', 'array of PWideChar');
              {$ENDIF}
              btNotificationVariant, btVariant: VCType := FindAndAddType(Owner, '!OPENARRAYOFVARIANT', 'array of Variant');
            {$IFNDEF PS_NOINT64}btS64:  VCType := FindAndAddType(Owner, '!OPENARRAYOFS64', 'array of Int64');{$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64:  VCType := FindAndAddType(Owner, '!OPENARRAYOFU64', 'array of UInt64');{$ENDIF}
              btChar: VCType := FindAndAddType(Owner, '!OPENARRAYOFCHAR', 'array of Char');
            {$IFNDEF PS_NOWIDESTRING}
              btWideString: VCType := FindAndAddType(Owner, '!OPENARRAYOFWIDESTRING', 'array of WideString');
              btUnicodeString: VCType := FindAndAddType(Owner, '!OPENARRAYOFUNICODESTRING', 'array of UnicodeString');
              btWideChar: VCType := FindAndAddType(Owner, '!OPENARRAYOFWIDECHAR', 'array of WideChar');
            {$ENDIF}
              btClass: VCType := FindAndAddType(Owner, '!OPENARRAYOFCLASS_' + FastUpperCase(Parser.OriginalToken), 'array of ' + FastUpperCase(Parser.OriginalToken));
              btRecord: VCType := FindAndAddType(Owner, '!OPENARRAYOFRECORD_'+FastUpperCase(Parser.OriginalToken), 'array of ' +FastUpperCase(Parser.OriginalToken));
              btEnum: VCType := FindAndAddType(Owner, '!OPENARRAYOFENUM_' + FastUpperCase(Parser.OriginalToken), 'array of ' + FastUpperCase(Parser.OriginalToken));
            else
              begin
                if Parser <> CustomParser then
                  Parser.Free;
                exit;
              end;
            end;
          end;
        end else if Parser.CurrTokenID = CSTII_Const then
          VCType := nil // any type
        else begin
          VCType := Owner.FindType(Parser.GetToken);
          if VCType = nil then
          begin
            if Parser <> CustomParser then
              Parser.Free
            else
              Owner.MakeError('', ecUnknownType, Parser.GetToken);
            Result := False;
            exit;
          end;
        end;
        lFirstParam := DestDecl.ParamCount;
        while Pos(tbtchar('|'), VNames) > 0 do
        begin
          with DestDecl.AddParam do
          begin
            {$IFDEF PS_USESSUPPORT}
            DeclareUnit:=Owner.fModule;
            {$ENDIF}
            DeclarePos := EPos;
            DeclareRow := ERow;
            DeclareCol := ECol;
            Mode := modifier;
            IsConst := lConst;
            OrgName := copy(VNames, 1, Pos(tbtchar('|'), VNames) - 1);
            aType := VCType;
          end;
          Delete(VNames, 1, Pos(tbtchar('|'), VNames));
        end;
        Parser.Next;
        if not Owner.ReadParamDefault(Parser, DestDecl, lFirstParam, Parser = CustomParser) then
        begin
          if Parser <> CustomParser then
            Parser.Free;
          Result := False;
          exit;
        end;
        if Parser.CurrTokenId = CSTI_CloseRound then
          break;
        if Parser.CurrTokenId <> CSTI_Semicolon then
        begin
          if Parser <> CustomParser then
            Parser.Free
          else
            Owner.MakeError('', ecSemiColonExpected, '');
          Result := False;
          exit;
        end;
        Parser.Next;
      end; {while}
    end; {if}
    Parser.Next;
  end; {if}
  if FuncType = 0 then
  begin
    if Parser.CurrTokenId <> CSTI_Colon then
    begin
      if Parser <> CustomParser then
        Parser.Free
      else
        Owner.MakeError('', ecColonExpected, '');
      Result := False;
      exit;
    end;

    Parser.Next;
    VCType := Owner.FindType(Parser.GetToken);
    if VCType = nil then
    begin
      if Parser <> CustomParser then
        Parser.Free
      else
        Owner.MakeError('', ecUnknownType, Parser.GetToken);
      Result := False;
      exit;
    end;
    Parser.Next;
  end
  else if FuncType = 2 then {constructor}
  begin
    VCType := Owner.FindType(FClassName)
  end else
    VCType := nil;
  DestDecl.Result := VCType;
//  if Parser <> CustomParser then
//    Parser.Free;
  if FuncType = 2 then
    Func := mftConstructor
  else if lClass then
    Func := mftStatic
  else
    Func := mftProc;

  { the directives, overload and a calling convention, in either order: the
    parser stays at the semicolon before what is none }
  if Parser.CurrTokenId = CSTI_SemiColon then
  begin
    Parser.StateSave(AParserState, pslFull);
    Parser.Next;
    while Parser.CurrTokenId = CSTI_Identifier do
    begin
      if IsWord('overload') then
        DestDecl.Overload := True
      else if IsWord('safecall') then
        CC := cdSafecall
      else if IsWord('stdcall') then
        CC := cdStdCall
      else if IsWord('pascal') then
        CC := cdPascal
      else if IsWord('cdecl') then
        CC := cdCdecl
      else if IsWord('register') then
        CC := cdRegister
      else if lClass and IsWord('static') then
        lStatic := True
      else
        Break;
      { a directive with no semicolon after it: the parser stays at it }
      Parser.StateSave(AParserState, pslFull);
      Parser.Next;
      if Parser.CurrTokenId <> CSTI_SemiColon then
        Break;
      Parser.StateSave(AParserState, pslFull);
      Parser.Next;
    end;
    Parser.StateRestore(AParserState);
  end;

  if Parser <> CustomParser then
    Parser.Free;

  { a class method without static has a Self, the class, which a routine of its name has not }
  Result := lStatic = lClass;
end;



{$IFDEF PS_USESSUPPORT}
function _ScopeRank(aCompiler : TPSPascalCompiler;
              const aModule   : tbtString)
                              : Longint; forward;
{$ENDIF}

{ The routine the name aName (upper case) means in the module being compiled:
  a routine of the script, its number in aNumber, or a host's the script has
  not used yet, in aRegProc; InvalidVal and nil where nothing has the name.
  The newest first; a routine of the system scope after any other, since the
  compiler's own code may have added it; and after those a routine of a module
  the one being compiled reaches only through another unit or not at all. }
procedure _LocateProc(      aCompiler : TPSPascalCompiler;
                      const aName     : tbtString;
                        out aNumber   : Cardinal;
                        out aRegProc  : TPSRegProc);
var
  lHash   : Longint;
  lIdx    : Longint;
  lProc   : TPSProcedure;
  lReg    : TPSRegProc;
  lSystem : Cardinal;
  lFar    : Cardinal;
  lFarReg : TPSRegProc;
  {$IFDEF PS_USESSUPPORT}
  lModule : tbtString;
  {$ENDIF}
begin
  aNumber := InvalidVal;
  aRegProc := nil;
  lSystem := InvalidVal;
  lFar := InvalidVal;
  lFarReg := nil;
  lHash := MakeHash(aName);
  for lIdx := Pred(aCompiler.FProcs.Count) downto 0 do begin
    lProc := aCompiler.FProcs.Data^[lIdx];
    if lProc.ClassType = TPSInternalProcedure then begin
      if (TPSInternalProcedure(lProc).NameHash <> lHash) or (TPSInternalProcedure(lProc).Name <> aName) then
        Continue;
      {$IFDEF PS_USESSUPPORT}
      lModule := TPSInternalProcedure(lProc).DeclareUnit;
      {$ENDIF}
    end else begin
      if (TPSExternalProcedure(lProc).RegProc.NameHash <> lHash) or
         (TPSExternalProcedure(lProc).RegProc.Name <> aName) then
        Continue;
      {$IFDEF PS_USESSUPPORT}
      lModule := TPSExternalProcedure(lProc).DeclareUnit;
      if lModule = 'System' then
      {$ENDIF}
      begin
        if lSystem = InvalidVal then
          lSystem := lIdx;
        Continue;
      end;
    end;
    {$IFDEF PS_USESSUPPORT}
    if _ScopeRank(aCompiler, lModule) = 0 then begin
      if lFar = InvalidVal then
        lFar := lIdx;
      Continue;
    end;
    {$ENDIF}
    aNumber := lIdx;
    Exit;
  end;
  if lSystem <> InvalidVal then begin
    aNumber := lSystem;
    Exit;
  end;
  for lIdx := Pred(aCompiler.FRegProcs.Count) downto 0 do begin
    lReg := aCompiler.FRegProcs[lIdx];
    if (lReg.NameHash = lHash) and (lReg.Name = aName) then begin
      {$IFDEF PS_USESSUPPORT}
      if _ScopeRank(aCompiler, lReg.DeclareUnit) = 0 then begin
        if lFarReg = nil then
          lFarReg := lReg;
        Continue;
      end;
      {$ENDIF}
      aRegProc := lReg;
      Exit;
    end;
  end;
  aNumber := lFar;
  if lFar = InvalidVal then
    aRegProc := lFarReg;
end;

{ a routine of that name in the script, or registered and not used yet }
function _IsRegisteredName(aComp: TPSPascalCompiler; const aName: tbtString): Boolean;
var
  lNo: Cardinal;
  lReg: TPSRegProc;
begin
  _LocateProc(aComp, FastUpperCase(aName), lNo, lReg);
  Result := (lNo <> InvalidVal) or (lReg <> nil);
end;

function TPSPascalCompiler.FindProc(const aName: tbtString; AllowReg: Boolean = True): Cardinal;
var
  lRegProc : TPSRegProc;
begin
  if FProcs = nil then
  begin
    Result := InvalidVal;
    Exit;
  end;
  _LocateProc(Self, FastUpperCase(aName), Result, lRegProc);
  if Assigned(lRegProc) and AllowReg then
    Result := UseRegProc(lRegProc);
end; {findfunc}

function TPSPascalCompiler.FindSystemProc(const aName: tbtString): Cardinal;
var
  lName : tbtString;
  lHash : Longint;
  lIdx  : Longint;
  lProc : TPSProcedure;
  lReg  : TPSRegProc;
begin
  lName := FastUpperCase(aName);
  lHash := MakeHash(lName);
  for lIdx := Pred(FProcs.Count) downto 0 do begin
    lProc := FProcs.Data^[lIdx];
    if (lProc.ClassType = TPSExternalProcedure) and
       (TPSExternalProcedure(lProc).RegProc.NameHash = lHash) and
       (TPSExternalProcedure(lProc).RegProc.Name = lName)
       {$IFDEF PS_USESSUPPORT} and (TPSExternalProcedure(lProc).DeclareUnit = 'System'){$ENDIF} then begin
      Result := lIdx;
      Exit;
    end;
  end;
  for lIdx := Pred(FRegProcs.Count) downto 0 do begin
    lReg := FRegProcs[lIdx];
    if (lReg.NameHash = lHash) and (lReg.Name = lName)
       {$IFDEF PS_USESSUPPORT} and (lReg.DeclareUnit = 'System'){$ENDIF} then begin
      Result := UseRegProc(lReg);
      Exit;
    end;
  end;
  Result := InvalidVal;
end;

function TPSPascalCompiler.UseRegProc(aRegProc: TPSRegProc): Cardinal;
var
  lProc : TPSExternalProcedure;
begin
  lProc := TPSExternalProcedure.Create;
  lProc.RegProc := aRegProc;
  {$IFDEF PS_USESSUPPORT}
  lProc.DeclareUnit := aRegProc.DeclareUnit;
  {$ENDIF}
  FProcs.Add(lProc);
  { before the notification, whose handler can use other routines }
  Result := FProcs.Count - 1;
  if @FOnUseRegProc <> nil then
    FOnUseRegProc(Self, FParser.CurrTokenPos, aRegProc.Name);
end;

function TPSPascalCompiler.UseExternalProc(const Name: tbtString): TPSParametersDecl;
var
  ProcNo: cardinal;
  proc: TPSProcedure;
begin
  ProcNo := FindProc(FastUppercase(Name));
  if ProcNo = InvalidVal then Result := nil
  else
  begin
    proc := TPSProcedure(FProcs[ProcNo]);
    if Proc is TPSExternalProcedure then
    begin
      Result := TPSExternalProcedure(Proc).RegProc.Decl;
    end else result := nil;
  end;
end;



function TPSPascalCompiler.FindBaseType(BaseType: TPSBaseType): TPSType;
var
  l: Longint;
  x: TPSType;
begin
  for l := 0 to FTypes.Count -1 do
  begin
    X := FTypes[l];
    if (x.BaseType = BaseType) and ((x.ClassType = TPSType) or (x.ClassType = TPSVariantType)) then
    begin
      Result := at2ut(x);
      exit;
    end;
  end;
  if BaseType in [btVariant, btNotificationVariant] then
    X := TPSVariantType.Create
  else
    X := TPSType.Create;
  x.Name := '';
  x.BaseType := BaseType;
  {$IFDEF PS_USESSUPPORT}
  x.DeclareUnit:=fModule;
  {$ENDIF}
  x.DeclarePos := InvalidVal;
  x.DeclareCol := 0;
  x.DeclareRow := 0;
  if Assigned(FOnAddType) then
    FOnAddType(Self, x);
  FTypes.Add(x);
  Result := at2ut(x);
end;

function TPSPascalCompiler.MakeDecl(decl: TPSParametersDecl): tbtString;
var
  i: Longint;
begin
  if Decl.Result = nil then result := '0' else
  result := Decl.Result.Name;

  for i := 0 to decl.ParamCount -1 do
  begin
    if decl.GetParam(i).Mode = pmIn then
      Result := Result + ' @'
    else
      Result := Result + ' !';
    Result := Result + decl.GetParam(i).aType.Name;
  end;
end;


{ TPSPascalCompiler }

const
  BtTypeCopy = 255;


type
  TFuncType = (ftProc, ftFunc);

function PS_mi2s(i: Cardinal): tbtString;
begin
  SetLength(Result, 4);
  Cardinal((@Result[1])^) := i;
end;

function PS_mi2d(i: Cardinal): TbtAnsiString;
begin
  SetLength(Result, 4);
  Cardinal((@Result[1])^) := i;
end;




function TPSPascalCompiler.AddType(const Name: tbtString; const BaseType: TPSBaseType): TPSType;
begin
  if FProcs = nil then
    raise EPSCompilerException.Create(RPS_OnUseEventOnly);

  if not(AllowDuplicateRegister) and IsDuplicate(FastUpperCase(Name),[dcTypes, dcProcs, dcVars]) then
      Raise EPSCompilerException.CreateFmt(RPS_DuplicateIdent, [Name]);

  case BaseType of
    btProcPtr: Result := TPSProceduralType.Create;
    BtTypeCopy: Result := TPSTypeLink.Create;
    btRecord: Result := TPSRecordType.Create;
    btArray: Result := TPSArrayType.Create;
    btStaticArray: Result := TPSStaticArrayType.Create;
    btEnum: Result := TPSEnumType.Create;
    btClass: Result := TPSClassType.Create;
    btExtClass: REsult := TPSUndefinedClassType.Create;
    btNotificationVariant, btVariant: Result := TPSVariantType.Create;
{$IFNDEF PS_NOINTERFACES}
    btInterface: Result := TPSInterfaceType.Create;
{$ENDIF}
  else
    Result := TPSType.Create;
  end;
  Result.Name := FastUppercase(Name);
  Result.OriginalName := Name;
  Result.BaseType := BaseType;
  {$IFDEF PS_USESSUPPORT}
  Result.DeclareUnit:=fModule;
  {$ENDIF}
  Result.DeclarePos := InvalidVal;
  Result.DeclareCol := 0;
  Result.DeclareRow := 0;
  if Assigned(FOnAddType) then
    FOnAddType(Self, Result);
  FTypes.Add(Result);
end;

function TPSPascalCompiler.AddType(const Name: TbtString; TypeInfo: PTypeInfo): TPSType;
var
  TypeName, s, s2: TbtString;
  TypeData: PTypeData;
  i: Longint;
  el: PTypeInfo;
  {$IFNDEF FPC}
  pp: PAnsiChar;
  Flags: TParamFlags;
  {$ENDIF}
  {$IFDEF DELPHI2010UP}
  ctx: TRttiContext;
  {$ENDIF}

  function TypeInfoName(ti: PTypeInfo): TbtString;
  begin
    Result := TbtString(string(ti^.Name));
  end;

begin
  if FProcs = nil then
    raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  if TypeInfo = nil then
    raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterType, ['nil']);
  if Name = '' then
    TypeName := TypeInfoName(TypeInfo)
  else
    TypeName := Name;
  TypeData := GetTypeData(TypeInfo);
  case TypeInfo^.Kind of
    tkInteger:
      case TypeData^.OrdType of
        otSByte: Result := AddType(TypeName, btS8);
        otUByte: Result := AddType(TypeName, btU8);
        otSWord: Result := AddType(TypeName, btS16);
        otUWord: Result := AddType(TypeName, btU16);
        otULong: Result := AddType(TypeName, btU32);
      else
        Result := AddType(TypeName, btS32); // otSLong
      end;
    // the char/string kinds are registered as copies of the standard types so
    // they automatically follow the PS_NATIVESTRINGS mapping
    tkChar: Result := AddTypeCopyN(TypeName, 'AnsiChar');
    {$IFNDEF PS_NOWIDESTRING}
    tkWChar: Result := AddTypeCopyN(TypeName, 'WideChar');
    {$ENDIF}
    tkEnumeration:
      if (Name <> '') and (FindType(FastUppercase(TypeInfoName(TypeInfo))) is TPSEnumType) then
        { a second name of a registered enumeration is that type, as T19 = TLangSub is in Delphi: no second set
          of its members }
        Result := AddTypeCopyN(TypeName, TypeInfoName(TypeInfo))
      else
      begin
        s := '(';
        for i := TypeData^.MinValue to TypeData^.MaxValue do
          s := s + TbtString(GetEnumName(TypeInfo, i)) + ',';
        s[Length(s)] := ')'; // replace the trailing comma
        Result := AddTypeS(TypeName, s);
      end;
    tkFloat:
      case TypeData^.FloatType of
        ftSingle: Result := AddType(TypeName, btSingle);
        ftDouble: Result := AddType(TypeName, btDouble);
        ftExtended: Result := AddType(TypeName, btExtended);
        ftCurr: Result := AddType(TypeName, btCurrency);
      else // ftComp has no script equivalent
        raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterType, [TypeName]);
      end;
    tkString, // ShortString: mapped to AnsiString (no length-limit semantics)
    {$IFDEF FPC}tkAString,{$ENDIF}
    tkLString: Result := AddTypeCopyN(TypeName, 'AnsiString');
    {$IFNDEF PS_NOWIDESTRING}
    tkWString: Result := AddTypeCopyN(TypeName, 'WideString');
    {$if declared(tkUString)}
    tkUString: Result := AddTypeCopyN(TypeName, 'UnicodeString');
    {$ifend}
    {$ENDIF}
    tkVariant: Result := AddTypeCopyN(TypeName, 'Variant');
    {$IFNDEF PS_NOINT64}
    {$if declared(tkInt64)}
    tkInt64:
      {$IFNDEF PS_NOUINT64}
      // UInt64 type infos have MaxInt64Value < MinInt64Value (0..-1 pattern)
      if TypeData^.MaxInt64Value < TypeData^.MinInt64Value then
        Result := AddType(TypeName, btU64)
      else
      {$ENDIF}
        Result := AddType(TypeName, btS64);
    {$ifend}
    {$ENDIF}
    {$IFNDEF FPC} // FPC's TTypeData layouts differ for the kinds below
    tkSet:
      begin
        if TypeData^.CompType = nil then
          raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterType, [TypeName]);
        el := TypeData^.CompType^;
        s2 := TypeInfoName(el);
        if FindType(FastUpperCase(s2)) = nil then
          AddType('', el); // register the element type first
        Result := AddTypeS(TypeName, 'set of ' + s2);
      end;
    tkDynArray:
      begin
        el := nil;
        if TypeData^.elType2 <> nil then
          el := TypeData^.elType2^
        else if TypeData^.elType <> nil then
          el := TypeData^.elType^;
        if el = nil then
          raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterType, [TypeName]);
        s2 := TypeInfoName(el);
        if FindType(FastUpperCase(s2)) = nil then
          AddType('', el); // register the element type first
        Result := AddTypeS(TypeName, 'array of ' + s2);
      end;
    tkMethod:
      begin
        case TypeData^.MethodKind of
          mkProcedure: s := 'procedure(';
          mkFunction: s := 'function(';
        else // constructors/class methods have no script proc-type equivalent
          raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterType, [TypeName]);
        end;
        // ParamList layout (stable since Delphi 2): per parameter
        // TParamFlags + name: ShortString + type name: ShortString,
        // afterwards the result type name for mkFunction
        pp := PAnsiChar(@TypeData^.ParamList);
        for i := 1 to TypeData^.ParamCount do
        begin
          if i > 1 then
            s := s + '; ';
          Flags := TParamFlags(Pointer(pp)^);
          Inc(pp, SizeOf(TParamFlags));
          if pfVar in Flags then
            s := s + 'var '
          else if pfOut in Flags then
            s := s + 'out '
          else if pfConst in Flags then
            s := s + 'const ';
          s := s + TbtString(PShortString(pp)^) + ': ';
          Inc(pp, Length(PShortString(pp)^) + 1);
          if pfArray in Flags then
            s := s + 'array of ';
          s := s + TbtString(PShortString(pp)^);
          Inc(pp, Length(PShortString(pp)^) + 1);
        end;
        s := s + ')';
        if TypeData^.MethodKind = mkFunction then
          s := s + ': ' + TbtString(PShortString(pp)^);
        Result := AddTypeS(TypeName, s);
      end;
    {$ENDIF !FPC}
    {$IFDEF DELPHI2010UP}
    tkRecord{$if declared(tkMRecord)}, tkMRecord{$ifend}:
      Result := AddRecordWithRTTI(TypeName, TypeInfo);
    tkArray: // named static array types ('TBuf = array[0..7] of X')
      begin
        ctx := TRttiContext.Create;
        try
          Result := AddTypeS(TypeName, RttiFieldTypeDecl(ctx.GetType(TypeInfo)));
        finally
          ctx.Free;
        end;
      end;
    {$ENDIF}
    // not mappable automatically: tkClass/tkInterface (use the class/interface
    // importers), tkPointer, tkClassRef, tkProcedure
    // (tkRecord/tkArray need the extended RTTI and are Delphi-2010+ only)
  else
    raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterType, [TypeName]);
  end;
end;

function TPSPascalCompiler.AddType(TypeInfo: PTypeInfo): TPSType;
begin
  Result := AddType('', TypeInfo);
end;

{$IFDEF DELPHI2010UP}
// script identifier for a type; unknown types are registered recursively,
// non-identifier characters in RTTI names ('TArray<System.Byte>') sanitized
function TPSPascalCompiler.RttiTypeName(ARttiType: Pointer): TbtString;
var
  t: TRttiType;
  j: Integer;
begin
  t := TRttiType(ARttiType);
  Result := TbtString(t.Name);
  // 'string' and 'Char' are mode-dependent aliases in Pascal Script (Ansi
  // without PS_NATIVESTRINGS) -- map them by their exact RTTI kind instead
  {$IFNDEF PS_NOWIDESTRING}
  {$if declared(tkUString)}
  if (t.TypeKind = tkUString) and SameText(string(Result), 'string') then
    Result := 'UnicodeString'
  else
  {$ifend}
  if (t.TypeKind = tkWChar) and SameText(string(Result), 'Char') then
    Result := 'WideChar'
  else
  if (t.TypeKind = tkWString) and SameText(string(Result), 'WideString') then
    Result := 'WideString';
  {$ENDIF}
  for j := 1 to Length(Result) do
    {$if declared(CharInSet)}
    if NOT CharInSet(Result[j],   [TbtChar('A')..TbtChar('Z'), TbtChar('a')..TbtChar('z'), TbtChar('0')..TbtChar('9'), TbtChar('_')]) then
    {$else}
    if NOT (         Result[j] in [TbtChar('A')..TbtChar('Z'), TbtChar('a')..TbtChar('z'), TbtChar('0')..TbtChar('9'), TbtChar('_')]) then
    {$ifend}
      Result[j] := '_';
  if (Result = '') or
     {$if declared(CharInSet)}
     CharInSet(Result[1],   [TbtChar('0')..TbtChar('9')])
     {$else}
     (         Result[1] in [TbtChar('0')..TbtChar('9')])
     {$ifend}
     then
    Result := '_' + Result;
  if FindType(FastUpperCase(Result)) = nil then
  begin
    if t.TypeKind in [tkRecord{$if declared(tkMRecord)}, tkMRecord{$ifend}] then
      AddRecordWithRTTI(Result, t.Handle)
    else
      AddType(Result, t.Handle);
  end;
end;

// declaration text for a field/element type; static arrays become inline
// 'array[0..n-1] of El' (works for anonymous element chains as well)
function TPSPascalCompiler.RttiFieldTypeDecl(ARttiType: Pointer): TbtString;
var
  t: TRttiType;
begin
  t := TRttiType(ARttiType);
  if t is TRttiArrayType then
  begin
    if TRttiArrayType(t).DimensionCount <> 1 then
      raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterType, [TbtString(t.Name)]);
    Result := 'array[0..' + TbtString(SysUtils.IntToStr(TRttiArrayType(t).TotalElementCount - 1)) +
      '] of ' + RttiFieldTypeDecl(TRttiArrayType(t).ElementType);
  end
  else
    Result := RttiTypeName(t);
end;

function TPSPascalCompiler.AddRecordWithRTTI(const Name: TbtString; const ATypeInfo: PTypeInfo): TPSType;
var
  ctx: TRttiContext;
  rt, ft: TRttiType;
  fields: TArray<TRttiField>;
  i: Integer;
  TypeName, Decl: TbtString;
  PackedOfs: Integer;
  lGaps: Boolean;
begin
  if FProcs = nil then
    raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  if (ATypeInfo = nil) or
    not (ATypeInfo^.Kind in [tkRecord{$if declared(tkMRecord)}, tkMRecord{$ifend}]) then
    raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterType, ['nil']);
  if Name = '' then
    TypeName := TbtString(string(ATypeInfo^.Name))
  else
    TypeName := Name;
  ctx := TRttiContext.Create;
  try
    rt := ctx.GetType(ATypeInfo);
    fields := rt.GetFields;
    if Length(fields) = 0 then
      raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterType, [TypeName]);
    Decl := '';
    PackedOfs := 0;
    lGaps := False;
    for i := 0 to High(fields) do
    begin
      ft := fields[i].FieldType;
      if ft = nil then // anonymous types (e.g. 'array[0..7] of X' inline) have no RTTI
        raise EPSCompilerException.CreateFmt(RPS_RecordFieldNoRTTI, [TypeName, TbtString(fields[i].Name)]);
      { a variant part: its fields overlap, and RTTI does not tell its arms apart; the host declares it with
        AddTypeS }
      if fields[i].Offset < PackedOfs then
        raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterType, [TypeName]);
      if fields[i].Offset <> PackedOfs then
        lGaps := True;
      Decl := Decl + TbtString(fields[i].Name) + ': ' + RttiFieldTypeDecl(ft) + '; ';
      PackedOfs := fields[i].Offset + ft.TypeSize;
    end;
    if PackedOfs <> rt.TypeSize then // tail padding
      lGaps := True;
    { one without gaps as packed, which keeps it so wherever it is a field;
      the run time aligns the fields of one with gaps as this compiler did.
      ponytail: a contiguous record that is not packed natively gets
      alignment 1 as a field of a script record; RTTI does not say packed }
    if lGaps then
      Decl := 'record ' + Decl + 'end;'
    else
      Decl := 'packed record ' + Decl + 'end;';
    Result := AddTypeS(TypeName, Decl);
  finally
    ctx.Free;
  end;
end;
{$ENDIF}

function TPSPascalCompiler.AddFunction(const Header: tbtString; Silent : Boolean = False): TPSRegProc;
var
  Parser: TPSPascalParser;
  i: Integer;
  IsFunction: Boolean;
  VNames, Name: tbtString;
  Decl: TPSParametersDecl;
  modifier: TPSParameterMode;
  lConst: Boolean;
  VCType: TPSType;
  x: TPSRegProc;
begin
  if FProcs = nil then
    raise EPSCompilerException.Create(RPS_OnUseEventOnly);

  Parser := TPSPascalParser.Create;
  Parser.SetText(Header);
  Decl := TPSParametersDecl.Create;
{$IFNDEF DELPHI25UP} // DELPHI_TOKYO_UP
  x := nil;
{$ENDIF}
  try
    if Parser.CurrTokenId = CSTII_Function then
      IsFunction := True
    else if Parser.CurrTokenId = CSTII_Procedure then
      IsFunction := False
    else
      Raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterFunction, ['']);
    Parser.Next;
    if Parser.CurrTokenId <> CSTI_Identifier then
      Raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterFunction, ['']);
    Name := Parser.OriginalToken;
    Parser.Next;
    if Parser.CurrTokenId = CSTI_OpenRound then
    begin
      Parser.Next;
      if Parser.CurrTokenId <> CSTI_CloseRound then
      begin
        while True do
        begin
          lConst := False;
          if Parser.CurrTokenId = CSTII_Out then
          begin
            Modifier := pmOut;
            Parser.Next;
          end else
          if Parser.CurrTokenId = CSTII_Const then
          begin
            Modifier := pmIn;
            lConst := True;
            Parser.Next;
          end else
          if Parser.CurrTokenId = CSTII_Var then
          begin
            modifier := pmInOut;
            Parser.Next;
          end
          else
            modifier := pmIn;
          if Parser.CurrTokenId <> CSTI_Identifier then
            raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterFunction, [Name]);
          if _ParamRepeated(Decl, Parser.GetToken, '') then
            raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterFunction, [Name]);
          VNames := Parser.OriginalToken + '|';
          Parser.Next;
          while Parser.CurrTokenId = CSTI_Comma do
          begin
            Parser.Next;
            if Parser.CurrTokenId <> CSTI_Identifier then
              Raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterFunction, [Name]);
            if _ParamRepeated(Decl, Parser.GetToken, VNames) then
              raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterFunction, [Name]);
            VNames := VNames + Parser.OriginalToken + '|';
            Parser.Next;
          end;
          if Parser.CurrTokenId <> CSTI_Colon then
            Raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterFunction, [Name]);
          Parser.Next;
          VCType := FindType(Parser.GetToken);
          if VCType = nil then
            Raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterFunction, [Name]);
          while Pos(tbtchar('|'), VNames) > 0 do
          begin
            with Decl.AddParam do
            begin
              Mode := modifier;
              IsConst := lConst;
              OrgName := copy(VNames, 1, Pos(tbtchar('|'), VNames) - 1);
              aType := VCType;
            end;
            Delete(VNames, 1, Pos(tbtchar('|'), VNames));
          end;
          Parser.Next;
          if Parser.CurrTokenId = CSTI_CloseRound then
            break;
          if Parser.CurrTokenId <> CSTI_Semicolon then
            Raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterFunction, [Name]);
          Parser.Next;
        end; {while}
      end; {if}
      Parser.Next;
    end; {if}
    if IsFunction then
    begin
      if Parser.CurrTokenId <> CSTI_Colon then
        Raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterFunction, [Name]);

      Parser.Next;
      VCType := FindType(Parser.GetToken);
      if VCType = nil then
        Raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterFunction, [Name]);
    end
    else
      VCType := nil;
    Decl.Result := VCType;
    X := TPSRegProc.Create;
    x.OrgName := Name;
    x.Name := FastUpperCase(Name);
    x.ExportName := True;
    {$IFDEF PS_USESSUPPORT}
    x.DeclareUnit := fModule;
    {$ENDIF}
    x.Decl.Assign(decl);
    if Decl.Result = nil then
    begin
      x.ImportDecl := x.ImportDecl + #0;
    end else
      x.ImportDecl := x.ImportDecl + #1;
    for i := 0 to Decl.ParamCount -1 do
    begin
      x.ImportDecl := x.ImportDecl + ParamModeBit(Decl.Params[i]);
    end;

    FRegProcs.Add(x);
    if NOT Silent AND Assigned( FOnAddFunction ) then
      FOnAddFunction( Header );
  finally
    Decl.Free;
    Parser.Free;
  end;
  Result := x;
end;

function TPSPascalCompiler.MakeHint(const Module: tbtString; E: TPSPascalCompilerHintType; const Param: tbtString): TPSPascalCompilerMessage;
var
  n: TPSPascalCompilerHint;
begin
  N := TPSPascalCompilerHint.Create;
  n.FHint := e;
  n.SetParserPos(FParser);
  {$IFNDEF PS_USESSUPPORT}
  n.FModuleName := Module;
  {$ELSE}
  if Module <> '' then
    n.FModuleName := Module
  else if (fUsesParser <> nil) and (FParser = fUsesParser) then
    n.FModuleName := fUsesModule
  else
    n.FModuleName := fModule;
  {$ENDIF}
  n.FParam := Param;
  FMessages.Add(n);
  Result := n;
end;

function TPSPascalCompiler.MakeError(const Module: tbtString; E:
  TPSPascalCompilerErrorType; const Param: tbtString): TPSPascalCompilerMessage;
var
  n: TPSPascalCompilerError;
begin
  N := TPSPascalCompilerError.Create;
  n.FError := e;
  n.SetParserPos(FParser);
  {$IFNDEF PS_USESSUPPORT}
  n.FModuleName := Module;
  {$ELSE}
  if Module <> '' then
    n.FModuleName := Module
  else if (fUsesParser <> nil) and (FParser = fUsesParser) then
    n.FModuleName := fUsesModule
  else
    n.FModuleName := fModule;
  {$ENDIF}
  n.FParam := Param;
  FMessages.Add(n);
  Result := n;
end;

function TPSPascalCompiler.MakeWarning(const Module: tbtString; E:
  TPSPascalCompilerWarningType; const Param: tbtString): TPSPascalCompilerMessage;
var
  n: TPSPascalCompilerWarning;
begin
  N := TPSPascalCompilerWarning.Create;
  n.FWarning := e;
  n.SetParserPos(FParser);
  {$IFNDEF PS_USESSUPPORT}
  n.FModuleName := Module;
  {$ELSE}
  if Module <> '' then
    n.FModuleName := Module
  else if (fUsesParser <> nil) and (FParser = fUsesParser) then
    n.FModuleName := fUsesModule
  else
    n.FModuleName := fModule;
  {$ENDIF}
  n.FParam := Param;
  FMessages.Add(n);
  Result := n;
end;

procedure TPSPascalCompiler.Clear;
var
  l: Longint;
begin
  FDebugOutput := '';
  FOutput := '';
  for l := 0 to FMessages.Count - 1 do
    TPSPascalCompilerMessage(FMessages[l]).Free;
  FMessages.Clear;
  for L := FAutoFreeList.Count -1 downto 0 do
    TObject(FAutoFreeList[l]).Free;
  FAutoFreeList.Clear;
end;

procedure CopyVariantContents(Src, Dest: PIfRVariant);
begin
  case src.FType.BaseType of
    btu8, bts8: dest^.tu8 := src^.tu8;
    btu16, bts16: dest^.tu16 := src^.tu16;
    btenum, btu32, bts32, btProcPtr: dest^.tu32 := src^.tu32;
    btsingle: Dest^.tsingle := src^.tsingle;
    btdouble: Dest^.tdouble := src^.tdouble;
    btextended: Dest^.textended := src^.textended;
    btCurrency: Dest^.tcurrency := Src^.tcurrency;
    btchar, btAnsiChar: Dest^.tchar := src^.tchar;
    {$IFNDEF PS_NOINT64}bts64: dest^.ts64 := src^.ts64;{$ENDIF}
    {$IFNDEF PS_NOUINT64}btu64: dest^.tu64 := src^.tu64;{$ENDIF}
    btset, btstring: tbtstring(dest^.tstring) := tbtstring(src^.tstring);
    btAnsiString: TbtAnsiString(dest^.tstring) := TbtAnsiString(src^.tstring);
    {$IFNDEF PS_NOWIDESTRING}
    btunicodestring: tbtunicodestring(dest^.tunistring) := tbtunicodestring(src^.tunistring);
    btwidestring: tbtwidestring(dest^.twidestring) := tbtwidestring(src^.twidestring);
    btwidechar: Dest^.twidechar := src^.twidechar;
    {$ENDIF}
    btType: dest^.ttype := src^.ttype;
  end;
end;

procedure InitializeVariant(Vari: PIfRVariant; FType: TPSType);
begin
  FillChar(vari^, SizeOf(TIfRVariant), 0);
  if FType.BaseType = btSet then
  begin
    SetLength(tbtstring(vari^.tstring), TPSSetType(FType).ByteSize);
    fillchar(tbtstring(vari^.tstring)[1], length(tbtstring(vari^.tstring)), 0);
  end;
  vari^.FType := FType;
end;

function NewVariant(FType: TPSType): PIfRVariant;
begin
  New(Result);
  InitializeVariant(Result, FType);
end;

function DuplicateVariant(Src: PIfRVariant): PIfRVariant;
begin
  New(Result);
  InitializeVariant(Result, Src^.FType);
  CopyVariantContents(Src, Result);
end;

procedure FinalizeA(var s: tbtString); overload; begin s := ''; end;
{$IFNDEF PS_NOWIDESTRING}
procedure FinalizeW(var s: tbtwidestring); overload; begin s := ''; end;
procedure FinalizeU(var s: tbtunicodestring); overload; begin s := ''; end;
{$ENDIF}
procedure FinalizeVariant(var p: TIfRVariant);
begin
  if (p.FType.BaseType = btString) or (p.FType.basetype = btSet) then
    finalizeA(tbtstring(p.tstring))
  else if p.FType.BaseType = btAnsiString then
    TbtAnsiString(p.tstring) := ''
  {$IFNDEF PS_NOWIDESTRING}
  else if p.FType.BaseType = btWideString then
    finalizeW(tbtWideString(p.twidestring)) // tbtwidestring
  else if p.FType.BaseType = btUnicodeString then
    finalizeU(tbtUnicodeString(p.tunistring)); // tbtunistring
  {$ENDIF}
end;

procedure DisposeVariant(p: PIfRVariant);
begin
  if p <> nil then
  begin
    FinalizeVariant(p^);
    Dispose(p);
  end;
end;



function TPSPascalCompiler.GetTypeCopyLink(p: TPSType): TPSType;
begin
  if p = nil then
    Result := nil
  else
  if p.BaseType = BtTypeCopy then
  begin
    Result := TPSTypeLink(p).LinkTypeNo;
  end else Result := p;
end;


function DiffRec(p1, p2: TPSSubItem): Boolean;
begin
  if p1.ClassType = p2.ClassType then
  begin
    if P1.ClassType = TPSSubNumber then
      Result := TPSSubNumber(p1).SubNo <> TPSSubNumber(p2).SubNo
    else if P1.ClassType = TPSSubValue then
      Result := TPSSubValue(p1).SubNo <> TPSSubValue(p2).SubNo
    else
      Result := False;
  end else Result := True;
end;

function SameReg(x1, x2: TPSValue): Boolean;
var
  I: Longint;
begin
  if (x1.ClassType = x2.ClassType) and (X1 is TPSValueVar) then
  begin
    if
    ((x1.ClassType = TPSValueGlobalVar) and (TPSValueGlobalVar(x1).GlobalVarNo = TPSValueGlobalVar(x2).GlobalVarNo)) or
    ((x1.ClassType = TPSValueLocalVar) and (TPSValueLocalVar(x1).LocalVarNo = TPSValueLocalVar(x2).LocalVarNo)) or
    ((x1.ClassType = TPSValueParamVar) and (TPSValueParamVar(x1).ParamNo = TPSValueParamVar(x2).ParamNo)) or
    ((x1.ClassType = TPSValueAllocatedStackVar) and (TPSValueAllocatedStackVar(x1).LocalVarNo = TPSValueAllocatedStackVar(x2).LocalVarNo)) then
    begin
      if TPSValueVar(x1).GetRecCount <> TPSValueVar(x2).GetRecCount then
      begin
        Result := False;
        exit;
      end;
      for i := 0 to TPSValueVar(x1).GetRecCount -1 do
      begin
        if DiffRec(TPSValueVar(x1).RecItem[i], TPSValueVar(x2).RecItem[i]) then
        begin
          Result := False;
          exit;
        end;
      end;
      Result := True;
    end else Result := False;
  end
  else
    Result := False;
end;

function GetUInt(Src: PIfRVariant; var s: Boolean): Cardinal;
begin
  case Src.FType.BaseType of
    btU8: Result := Src^.tu8;
    btS8: Result := Src^.ts8;
    btU16: Result := Src^.tu16;
    btS16: Result := Src^.ts16;
    btU32: Result := Src^.tu32;
    btS32: Result := Src^.ts32;
    {$IFNDEF PS_NOINT64}
    bts64: Result := src^.ts64;
    {$ENDIF}
    {$IFNDEF PS_NOUINT64}
    btu64: Result := src^.tu64;
    {$ENDIF}
    btChar, btAnsiChar: Result := ord(Src^.tchar);
    {$IFNDEF PS_NOWIDESTRING}
    btWideChar: Result := ord(tbtwidechar(src^.twidechar));
    {$ENDIF}
    btEnum: Result := src^.tu32;
  else
    begin
      s := False;
      Result := 0;
    end;
  end;
end;

function GetInt(Src: PIfRVariant; var s: Boolean): Longint;
begin
  case Src.FType.BaseType of
    btU8: Result := Src^.tu8;
    btS8: Result := Src^.ts8;
    btU16: Result := Src^.tu16;
    btS16: Result := Src^.ts16;
    btU32: Result := Src^.tu32;
    btS32: Result := Src^.ts32;
    {$IFNDEF PS_NOINT64}
    bts64: Result := src^.ts64;
    {$ENDIF}
    {$IFNDEF PS_NOUINT64}
    btu64: Result := src^.tu64;
    {$ENDIF}
    btChar, btAnsiChar: Result := ord(Src^.tchar);
    {$IFNDEF PS_NOWIDESTRING}
    btWideChar: Result := ord(tbtwidechar(src^.twidechar));
    {$ENDIF}
    btEnum: Result := src^.ts32;
  else
    begin
      s := False;
      Result := 0;
    end;
  end;
end;

{$IFNDEF PS_NOINT64}
function GetInt64(Src: PIfRVariant; var s: Boolean): Int64;
begin
  case Src.FType.BaseType of
    btU8: Result := Src^.tu8;
    btS8: Result := Src^.ts8;
    btU16: Result := Src^.tu16;
    btS16: Result := Src^.ts16;
    btU32: Result := Src^.tu32;
    btS32: Result := Src^.ts32;
    bts64: Result := src^.ts64;
    btu64: Result := src^.tu64;
    btChar, btAnsiChar: Result := ord(Src^.tchar);
    {$IFNDEF PS_NOWIDESTRING}
    btWideChar: Result := ord(tbtwidechar(src^.twidechar));
    {$ENDIF}
    btEnum: Result := src^.ts32;
  else
    begin
      s := False;
      Result := 0;
    end;
  end;
end;
{$ENDIF}

{$IFNDEF PS_NOUINT64}
function GetUInt64(Src: PIfRVariant; var s: Boolean): UInt64;
begin
  case Src.FType.BaseType of
    btU8: Result := Src^.tu8;
    btS8: Result := Src^.ts8;
    btU16: Result := Src^.tu16;
    btS16: Result := Src^.ts16;
    btU32: Result := Src^.tu32;
    btS32: Result := Src^.ts32;
    bts64: Result := src^.ts64;
    btu64: Result := src^.tu64;
    btChar, btAnsiChar: Result := ord(Src^.tchar);
    {$IFNDEF PS_NOWIDESTRING}
    btWideChar: Result := ord(tbtwidechar(src^.twidechar));
    {$ENDIF}
    btEnum: Result := src^.tu32;
  else
    begin
      s := False;
      Result := 0;
    end;
  end;
end;
{$ENDIF}

{$IFDEF FPC_CURRENCY_IS_INT64}
{ Free Pascal makes Currency op real (+ - *) a Currency operation, and where
  Currency is an Int64 (x86_64) that rounds the real operand alone first:
  1 + 0.00005 would give 1.  Taken into a real first, the operation is the
  real one, as Delphi computes it. }
function _CurrAsReal(const c: Currency): Extended;
begin
  Result := c;
end;
{$ENDIF}

function GetReal(Src: PIfRVariant; var s: Boolean): Extended;
begin
  case Src.FType.BaseType of
    btU8: Result := Src^.tu8;
    btS8: Result := Src^.ts8;
    btU16: Result := Src^.tu16;
    btS16: Result := Src^.ts16;
    btU32: Result := Src^.tu32;
    btS32: Result := Src^.ts32;
    {$IFNDEF PS_NOINT64}
    bts64: Result := src^.ts64;
    {$ENDIF}
    {$IFNDEF PS_NOUINT64}
    btu64: Result := src^.tu64;
    {$ENDIF}
    btChar, btAnsiChar: Result := ord(Src^.tchar);
    {$IFNDEF PS_NOWIDESTRING}
    btWideChar: Result := ord(tbtwidechar(src^.twidechar));
    {$ENDIF}
    btSingle: Result := Src^.tsingle;
    btDouble: Result := Src^.tdouble;
    btCurrency: Result := SRc^.tcurrency;
    btExtended: Result := Src^.textended;
  else
    begin
      s := False;
      Result := 0;
    end;
  end;
end;

{$IFNDEF PS_NOINT64}
{ a constant array index as the Cardinal the run time compares: one outside a Cardinal becomes
  High(Cardinal), which every bounds check refuses }
function _ConstIndex(const aValue: Int64): Cardinal;
begin
  if (aValue < 0) or (aValue > High(Cardinal)) then
    Result := High(Cardinal)
  else
    Result := Cardinal(aValue);
end;
{$ENDIF}

function GetString(Src: PIfRVariant; var s: Boolean): tbtString;
begin
  case Src.FType.BaseType of
    btChar, btAnsiChar: Result := Src^.tchar;
    btString, btPChar: Result := tbtstring(src^.tstring);
    btAnsiString: Result := tbtstring(TbtAnsiString(src^.tstring));
    {$IFNDEF PS_NOWIDESTRING}
    btWideChar: Result := tbtstring(src^.twidechar);
    btWideString, btPWideChar: Result := tbtstring(tbtWideString(src^.twidestring));
    btUnicodeString: Result := tbtstring(tbtUnicodeString(src^.tunistring));
    {$ENDIF}
  else
    begin
      s := False;
      Result := '';
    end;
  end;
end;

{$IFNDEF PS_NOWIDESTRING}
function TPSPascalCompiler.GetWideString(Src: PIfRVariant; var s: Boolean): tbtwidestring;
begin
  case Src.FType.BaseType of
    btChar, btAnsiChar: Result := tbtWidestring(Src^.tchar);
    btString, btPChar: Result := tbtWidestring(tbtstring(src^.tstring));
    btAnsiString: Result := tbtWidestring(TbtAnsiString(src^.tstring));
    btWideChar: Result := src^.twidechar;
    btWideString, btPWideChar: Result := tbtWideString(src^.twidestring);
    btUnicodeString: result := tbtUnicodeString(src^.tunistring);
  else
    begin
      s := False;
      Result := '';
    end;
  end;
end;
function TPSPascalCompiler.GetUnicodeString(Src: PIfRVariant; var s: Boolean): tbtunicodestring;
begin
  case Src.FType.BaseType of
    btChar, btAnsiChar: Result := tbtunicodestring(Src^.tchar);
    btString, btPChar: Result := tbtunicodestring(tbtstring(src^.tstring));
    btAnsiString: Result := tbtunicodestring(TbtAnsiString(src^.tstring));
    btWideChar: Result := src^.twidechar;
    btWideString, btPWideChar: Result := tbtWideString(src^.twidestring);
    btUnicodeString: result := tbtUnicodeString(src^.tunistring);
  else
    begin
      s := False;
      Result := '';
    end;
  end;
end;
{$ENDIF}

procedure Set_Union(Dest, Src: PByteArray; ByteSize: Integer);
var
  i: Longint;
begin
  for i := ByteSize -1 downto 0 do
    Dest^[i] := Dest^[i] or Src^[i];
end;

procedure Set_Diff(Dest, Src: PByteArray; ByteSize: Integer);
var
  i: Longint;
begin
  for i := ByteSize -1 downto 0 do
    Dest^[i] := Dest^[i] and not Src^[i];
end;

procedure Set_Intersect(Dest, Src: PByteArray; ByteSize: Integer);
var
  i: Longint;
begin
  for i := ByteSize -1 downto 0 do
    Dest^[i] := Dest^[i] and Src^[i];
end;

procedure Set_Subset(Dest, Src: PByteArray; ByteSize: Integer; var Val: Boolean);
var
  i: Integer;
begin
  for i := ByteSize -1 downto 0 do
  begin
    if not (Src^[i] and Dest^[i] = Dest^[i]) then
    begin
      Val := False;
      exit;
    end;
  end;
  Val := True;
end;

procedure Set_Equal(Dest, Src: PByteArray; ByteSize: Integer; var Val: Boolean);
var
  i: Longint;
begin
  for i := ByteSize -1 downto 0 do
  begin
    if Dest^[i] <> Src^[i] then
    begin
      Val := False;
      exit;
    end;
  end;
  val := True;
end;

procedure Set_membership(Item: Longint; Src: PByteArray; var Val: Boolean);
begin
  Val := (Src^[Item shr 3] and (1 shl (Item and 7))) <> 0;
end;

procedure Set_MakeMember(Item: Longint; Src: PByteArray);
begin
  Src^[Item shr 3] := Src^[Item shr 3] or (1 shl (Item and 7));
end;

procedure ConvertToBoolean(SE: TPSPascalCompiler; FUseUsedTypes: Boolean; var1: PIFRVariant; b: Boolean);
begin
  FinalizeVariant(var1^);
  if FUseUsedTypes then
    Var1^.FType := se.at2ut(se.FDefaultBoolType)
  else
    Var1^.FType := Se.FDefaultBoolType;
  var1^.tu32 := Ord(b);
end;

procedure ConvertToString(SE: TPSPascalCompiler; FUseUsedTypes: Boolean; var1: PIFRVariant; const s: tbtString);
var
  atype: TPSType;
begin
  FinalizeVariant(var1^);
  atype := se.FindBaseType(btString);
  if FUseUsedTypes then
    InitializeVariant(var1, se.at2ut(atype))
  else
    InitializeVariant(var1, atype);
  tbtstring(var1^.tstring) := s;
end;
{$IFNDEF PS_NOWIDESTRING}
procedure ConvertToUnicodeString(SE: TPSPascalCompiler; FUseUsedTypes: Boolean; var1: PIFRVariant; const s: tbtunicodestring);
var
  atype: TPSType;
begin
  FinalizeVariant(var1^);
  atype := se.FindBaseType(btUnicodeString);
  if FUseUsedTypes then
    InitializeVariant(var1, se.at2ut(atype))
  else
    InitializeVariant(var1, atype);
  tbtunicodestring(var1^.tunistring) := s;
end;
{$ENDIF}
procedure ConvertToAnsiString(SE: TPSPascalCompiler; FUseUsedTypes: Boolean; var1: PIFRVariant; const s: TbtAnsiString);
var
  atype: TPSType;
begin
  FinalizeVariant(var1^);
  atype := se.FindBaseType(btAnsiString);
  if FUseUsedTypes then
    InitializeVariant(var1, se.at2ut(atype))
  else
    InitializeVariant(var1, atype);
  TbtAnsiString(var1^.tstring) := s;
end;

procedure ConvertToFloat(SE: TPSPascalCompiler; FUseUsedTypes: Boolean; var1: PIfRVariant; NewType: TPSType);
var
  vartemp: PIfRVariant;
  b: Boolean;
begin
  New(vartemp);
  b := false;
  if FUseUsedTypes then
    NewType := se.at2ut(NewType);
  InitializeVariant(vartemp, var1.FType);
  CopyVariantContents(var1, vartemp);
  FinalizeVariant(var1^);
  InitializeVariant(var1, newtype);
  case var1.ftype.basetype of
    btSingle:
      begin
        {$IFNDEF PS_NOUINT64}
        if vartemp.ftype.BaseType = btu64 then
          var1^.tsingle := GetUInt64(vartemp, b)
        else{$ENDIF}{$IFNDEF PS_NOINT64} if vartemp.ftype.BaseType = bts64 then
          var1^.tsingle := GetInt64(vartemp, b)
        else
        {$ENDIF}
        if (vartemp.ftype.BaseType = btu8) or (vartemp.ftype.BaseType = btu16) or (vartemp.ftype.BaseType = btu32) then
          var1^.tsingle := GetUInt(vartemp, b)
        else
          var1^.tsingle := GetInt(vartemp, b)
      end;
    btDouble:
      begin
        {$IFNDEF PS_NOINT64}
        if vartemp.ftype.BaseType = btu64 then
          var1^.tdouble := GetUInt64(vartemp, b)
        else if vartemp.ftype.BaseType = bts64 then
          var1^.tdouble := GetInt64(vartemp, b)
        else
        {$ENDIF}
        if (vartemp.ftype.BaseType = btu8) or (vartemp.ftype.BaseType = btu16) or (vartemp.ftype.BaseType = btu32) then
          var1^.tdouble := GetUInt(vartemp, b)
        else
          var1^.tdouble := GetInt(vartemp, b)
      end;
    btExtended:
      begin
        {$IFNDEF PS_NOINT64}
        if vartemp.ftype.BaseType = btu64 then
          var1^.textended := GetUInt64(vartemp, b)
        else if vartemp.ftype.BaseType = bts64 then
          var1^.textended := GetInt64(vartemp, b)
        else
        {$ENDIF}
        if (vartemp.ftype.BaseType = btu8) or (vartemp.ftype.BaseType = btu16) or (vartemp.ftype.BaseType = btu32) then
          var1^.textended:= GetUInt(vartemp, b)
        else
          var1^.textended:= GetInt(vartemp, b)
      end;
    btCurrency:
      begin
        {$IFNDEF PS_NOINT64}
        if vartemp.ftype.BaseType = btu64 then
          var1^.tcurrency := GetUInt64(vartemp, b)
        else if vartemp.ftype.BaseType = bts64 then
          var1^.tcurrency := GetInt64(vartemp, b)
        else
        {$ENDIF}
        if (vartemp.ftype.BaseType = btu8) or (vartemp.ftype.BaseType = btu16) or (vartemp.ftype.BaseType = btu32) then
          var1^.tcurrency:= GetUInt(vartemp, b)
        else
          var1^.tcurrency:= GetInt(vartemp, b)
      end;
  end;
  DisposeVariant(vartemp);
end;


function TPSPascalCompiler.IsCompatibleType(p1, p2: TPSType; Cast: Boolean; aEnumAsInt: Boolean = False): Boolean;
var
  ClassAsIntTypes: set of TPSBaseType;
begin
  { a script's Pointer, as Delphi's: it takes a pointer (a P-char, an object; nil elsewhere), a number only through a
    cast, and gives none without one }
  if (IsScriptPointer(p1) <> IsScriptPointer(p2)) and not Cast then
  begin
    Result := IsScriptPointer(p1) and (GetTypeCopyLink(p2).BaseType in [btPChar, btPAnsiChar, btClass, btArray
      {$IFNDEF PS_NOWIDESTRING}, btPWideChar{$ENDIF}]);
    exit;
  end;
  if
    ((p1.BaseType = btProcPtr) and (p2 = p1)) or
    (p1.BaseType = btPointer) or
    (p2.BaseType = btPointer) or
    ((p1.BaseType = btNotificationVariant) or (p1.BaseType = btVariant)) or
    ((p2.BaseType = btNotificationVariant) or (p2.BaseType = btVariant))  or
    (IsIntType(p1.BaseType) and IsIntType(p2.BaseType)) or
    (IsRealType(p1.BaseType) and IsIntRealType(p2.BaseType)) or
    (((p1.basetype = btPchar) or (p1.BaseType = btString)) and ((p2.BaseType = btString) or (p2.BaseType = btPchar) or
      // autocopy Array Of IntType into StrType
      ((TPSArrayType(p2).FBaseType in [btArray, btStaticArray]) and IsIntType(TPSArrayType(p2).ArrayTypeNo.FBaseType)) or
      (p2.BaseType = btChar))) or

    (((p1.basetype = btPchar) or (p1.BaseType = btString)) and (p2.BaseType = btChar)) or
    (((p1.BaseType = btArray) or (p1.BaseType = btStaticArray)) and (
    (p2.BaseType = btArray) or (p2.BaseType = btStaticArray)) and IsCompatibleType(TPSArrayType(p1).ArrayTypeNo, TPSArrayType(p2).ArrayTypeNo, False)) or
    ((p1.BaseType = btChar) and ( (p2.BaseType = btChar) or
      // autoconvert IntType into WideChar
      IsIntType(p2.BaseType))) or
    ((p1.BaseType = btSet) and (p2.BaseType = btSet)) or
    {$IFNDEF PS_NOWIDESTRING}
    ((p1.BaseType = btChar) and (p2.BaseType = btWideChar)) or 
    ((p1.BaseType = btWideChar) and (p2.BaseType = btChar)) or

    ((p1.BaseType = btWideChar) and ((p2.BaseType = btWideChar) or
      // autoconvert IntType into WideChar
      IsIntType(p2.BaseType))) or
    (((p1.basetype = btPwidechar) or (p1.BaseType = btWidestring)) and (p2.BaseType = btChar)) or
    (((p1.basetype = btPwidechar) or (p1.BaseType = btWidestring)) and (p2.BaseType = btWideChar)) or
    ((p1.basetype = btPwidechar) or (p1.BaseType = btWidestring)) and ((p2.BaseType = btString) or (p2.BaseType = btPchar) or 
    ((p2.basetype = btPwidechar) or (p2.BaseType = btWidestring) or
    // autocopy Array Of IntType into StrType
    ((TPSArrayType(p2).FBaseType in [btArray, btStaticArray]) and IsIntType(TPSArrayType(p2).ArrayTypeNo.FBaseType)) or
    (p2.BaseType = btUnicodeString))) or
    ((p1.BaseType = btWidestring) and ((p2.BaseType = btWidestring))) or
    ((p1.BaseType = btUnicodeString) and (p2.BaseType = btChar)) or
    ((p1.BaseType = btUnicodeString) and (p2.BaseType = btWideChar)) or
//    ((p1.BaseType = btUnicodeString) and ((p2.BaseType = btString) or (p2.BaseType = btPchar) or
    (((p1.basetype = btPwidechar) or (p1.BaseType = btUnicodeString)) and ((p2.BaseType = btString) or (p2.BaseType = btPchar) or
    (p2.basetype = btPwidechar) or (p2.basetype = btWidechar)or (p2.basetype = btwideString) or
    // autocopy Array Of IntType into StrType
    ((TPSArrayType(p2).FBaseType in [btArray, btStaticArray]) and IsIntType(TPSArrayType(p2).ArrayTypeNo.FBaseType)) or
    (p2.BaseType = btUnicodeString))) or
    ((p1.BaseType = btUnicodeString) and (p2.BaseType = btWidestring)) or
    (((p1.basetype = btPchar) or (p1.BaseType = btString)) and
      ((p2.BaseType = btWideString) or (p2.BaseType = btUnicodeString) or (p2.basetype = btPwidechar))) or
    ((p1.BaseType = btChar) and (p2.BaseType = btUnicodeString)) or
    (((p1.basetype = btPchar) or (p1.BaseType = btString)) and (p2.BaseType = btWidechar)) or
    (((p1.basetype = btPchar) or (p1.BaseType = btString)) and (p2.BaseType = btchar)) or
    {$ENDIF}

    // always-Ansi types (PS_NATIVESTRINGS): behave like btChar/btString/btPChar
    ((p1.BaseType = btAnsiChar) and ((p2.BaseType in [btAnsiChar, btChar{$IFNDEF PS_NOWIDESTRING}, btWideChar{$ENDIF}]) or IsIntType(p2.BaseType))) or
    ((p1.BaseType in [btChar{$IFNDEF PS_NOWIDESTRING}, btWideChar{$ENDIF}]) and (p2.BaseType = btAnsiChar)) or
    ((p1.BaseType in [btAnsiString, btPAnsiChar]) and ((p2.BaseType in [btAnsiString, btPAnsiChar, btAnsiChar,
      btString, btPchar, btChar{$IFNDEF PS_NOWIDESTRING}, btWideString, btUnicodeString, btWideChar, btPwidechar{$ENDIF}]) or
      // autocopy Array Of IntType into StrType
      ((TPSArrayType(p2).FBaseType in [btArray, btStaticArray]) and IsIntType(TPSArrayType(p2).ArrayTypeNo.FBaseType)))) or
    ((p1.BaseType in [btString, btPchar{$IFNDEF PS_NOWIDESTRING}, btWideString, btUnicodeString, btPwidechar{$ENDIF}]) and
      (p2.BaseType in [btAnsiString, btPAnsiChar, btAnsiChar])) or

    // autocopy StrType into Array Of IntType
    ( ((p2.BaseType = btArray) or (p2.BaseType = btStaticArray)) and IsIntType(TPSArrayType(p2).ArrayTypeNo.FBaseType) and IsStringOrCharType(p1.BaseType) ) or
    // autocopy Array Of IntType into StrType
    ( ((p1.BaseType = btArray) or (p1.BaseType = btStaticArray)) and IsIntType(TPSArrayType(p1).ArrayTypeNo.FBaseType) and IsStringOrCharType(p2.BaseType) ) or

    ((p1.BaseType = btRecord) and (p2.BaseType = btrecord) and (not IsVarInCompatible(p1, p2))) or
//    ((p1.BaseType = btEnum) and (p2.BaseType = btEnum)) or
//    (Cast and IsIntType(P1.BaseType) and (p2.baseType = btEnum)) or
//    (Cast and (p1.baseType = btEnum) and IsIntType(P2.BaseType))
    (IsBoolean(p1) and IsBoolean(p2)) or // every Boolean type takes any other, by its truth, as in Delphi
    ((p1.BaseType = btEnum) and (p2.BaseType = btEnum) and (p1.Name = p2.Name)) or // Only enums with the same could be compatible
    ((Cast or aEnumAsInt) and IsIntType(P1.BaseType) and (p2.baseType = btEnum)) or // no enum strict flag
    ((Cast or aEnumAsInt) and (p1.baseType = btEnum) and IsIntType(P2.BaseType))
    then
    Result := True
  else begin
    // nx change start - allow casting class -> nativeint and vice versa
    // only in a cast, as in Delphi: an object as an integer argument or the other way round is a type mismatch
    {$IF NOT Defined( PS_NOINT64 ) AND NOT Defined( PS_NOUINT64 )} if FExecIs64Bit then
      ClassAsIntTypes := [btU64, btS64]
    else {$IFEND}
      ClassAsIntTypes := [btU32, btS32];
    { Pointer(s), as in Delphi: the address of a text's characters }
    if Cast and IsScriptPointer(p1) and (p2.BaseType in [btString, btPChar, btAnsiString, btPAnsiChar, btArray
      {$IFNDEF PS_NOWIDESTRING}, btWideString, btUnicodeString, btPWideChar{$ENDIF}]) then
      Result := True
    else if p1.BaseType = btclass then
      Result := TPSClassType(p1).cl.IsCompatibleWith(p2) or (Cast and (p2.BaseType in ClassAsIntTypes))
    else if (p1.BaseType in ClassAsIntTypes) then
      Result := Cast and (p2.BaseType = btClass)
    // nx change end
{$IFNDEF PS_NOINTERFACES}
    else if p1.BaseType = btInterface then
      Result := TPSInterfaceType(p1).Intf.IsCompatibleWith(p2)
{$ENDIF}
    else if ((p1.BaseType = btExtClass) and (p2.BaseType = btExtClass)) then
      Result := TPSUndefinedClassType(p1).ExtClass.IsCompatibleWith(TPSUndefinedClassType(p2).ExtClass)
    else
      Result := False;
  end;
end;


function _NarrowToCurrency(out aDest: Currency; const aValue: Extended): Boolean; forward;

{ PreCalc's folding, which PreCalc runs with the floating-point exceptions
  masked }
{ whether an integer or Boolean constant is 0 in all its bytes }
function _ConstIsZero(aV: PIfRVariant): Boolean;
begin
  case aV.FType.BaseType of
    btU8, btS8: Result := aV^.tu8 = 0;
    btU16, btS16: Result := aV^.tu16 = 0;
    {$IFNDEF PS_NOINT64}
    btS64: Result := aV^.ts64 = 0;
    {$ENDIF}
    {$IFNDEF PS_NOUINT64}
    btU64: Result := aV^.tu64 = 0;
    {$ENDIF}
  else
    Result := aV^.tu32 = 0;
  end;
end;

function TPSPascalCompiler.DoPreCalc(FUseUsedTypes: Boolean; Var1Mod: Byte; var1: PIFRVariant; Var2Mod: Byte; Var2: PIfRVariant; Cmd: TPSBinOperatorType; Pos, Row, Col: Cardinal): Boolean;
  { var1=dest, var2=src }
const
  { the largest integer whose raw Currency units, the value times 10000, an
    Int64 holds }
  cCurrencyIntMax = 922337203685477;
var
  b: Boolean;
  lDone: Boolean;
  lRefused: Boolean;

  { An operation that makes a Currency is folded as Delphi folds it: + and - of
    a Currency and a Currency or an integer exactly, in raw units, any other one
    checked against its result taken as a real, and past the range of Currency
    the constant is refused. }

  { aV's value: a Currency's raw units, aIsInt False, or an integer, aIsInt
    True; False when aV is neither.  A UInt64 past High(Int64) is read as
    High(Int64), past the range of Currency either way }
  function RawOrInt(aV: PIfRVariant; out aRaw: Int64; out aIsInt: Boolean): Boolean;
  begin
    Result := True;
    aIsInt := True;
    case aV.FType.BaseType of
      btU8: aRaw := aV^.tu8;
      btS8: aRaw := aV^.ts8;
      btU16: aRaw := aV^.tu16;
      btS16: aRaw := aV^.ts16;
      btU32: aRaw := aV^.tu32;
      btS32: aRaw := aV^.ts32;
    {$IFNDEF PS_NOINT64}
      btS64: aRaw := aV^.ts64;
      btU64:
        begin
          aRaw := PInt64(@aV^.tu64)^;
          if aRaw < 0 then
            aRaw := High(Int64);
        end;
    {$ENDIF}
      btCurrency:
        begin
          aRaw := PInt64(@aV^.tcurrency)^;
          aIsInt := False;
        end;
    else
      Result := False;
    end;
  end;

  { aRaw + aOther into aRaw; False, aRaw unchanged, when the sum leaves the
    range of the raw units, which is Currency's }
  function AddRaw(var aRaw: Int64; aOther: Int64): Boolean;
  begin
    if aOther >= 0 then
      Result := aRaw <= High(Int64) - aOther
    else
      Result := aRaw >= Low(Int64) - aOther;
    if Result then
      aRaw := aRaw + aOther;
  end;

  { aRaw + aInt, or with aNegate aRaw - aInt, into aRaw, the integer taken in
    steps whose raw units an Int64 holds.  The steps all have one sign, so
    each partial sum lies between aRaw and the final one: one out of the range
    means the final one is.  An integer past twice Currency's largest is past
    the range whatever aRaw is }
  function AddIntToRaw(var aRaw: Int64; aInt: Int64; aNegate: Boolean): Boolean;
  var
    lStep: Int64;
  begin
    Result := (aInt >= -(2 * cCurrencyIntMax + 1)) and (aInt <= 2 * cCurrencyIntMax + 1);
    if not Result then
      exit;
    if aNegate then
      aInt := -aInt;
    while Result and (aInt <> 0) do
    begin
      if aInt > cCurrencyIntMax then
        lStep := cCurrencyIntMax
      else if aInt < -cCurrencyIntMax then
        lStep := -cCurrencyIntMax
      else
        lStep := aInt;
      Result := AddRaw(aRaw, lStep * 10000);
      aInt := aInt - lStep;
    end;
  end;

  { var1 made a Currency of the type of var2, a Currency, for an integer left
    operand: its value is set next }
  procedure TakeCurrencyType;
  var
    lType: TPSType;
  begin
    lType := var2^.FType;
    if FUseUsedTypes then
      lType := at2ut(lType);
    FinalizeVariant(var1^);
    InitializeVariant(var1, lType);
  end;

  { var1 + var2 or var1 - var2 of a Currency and a Currency or an integer, into
    var1, exactly: True when the operation is one of these, with aFits False
    past the range of Currency or at its minimum }
  function CurrencySum(out aFits: Boolean): Boolean;
  var
    lRaw1, lRaw2: Int64;
    lInt1, lInt2: Boolean;
  begin
    Result := (Cmd in [otAdd, otSub]) and RawOrInt(var1, lRaw1, lInt1) and RawOrInt(var2, lRaw2, lInt2) and
      not (lInt1 and lInt2);
    if not Result then
      exit;
    if lInt1 then
    begin
      { n + c, and n - c as -(c - n) }
      aFits := AddIntToRaw(lRaw2, lRaw1, Cmd = otSub);
      if Cmd = otSub then
      begin
        aFits := aFits and (lRaw2 <> Low(Int64));
        if aFits then
          lRaw2 := -lRaw2;
      end;
      lRaw1 := lRaw2;
    end else if lInt2 then
      aFits := AddIntToRaw(lRaw1, lRaw2, Cmd = otSub)
    else if Cmd = otAdd then
      aFits := AddRaw(lRaw1, lRaw2)
    else if lRaw2 = Low(Int64) then
      { - Low(Int64) is no Int64: High(Int64) and 1, steps of one sign }
      aFits := AddRaw(lRaw1, High(Int64)) and AddRaw(lRaw1, 1)
    else
      aFits := AddRaw(lRaw1, -lRaw2);
    { the minimum, -922337203685477.5808, is refused, as Delphi refuses it as a
      constant: no folded constant then holds a value whose negation is past
      the range }
    aFits := aFits and (lRaw1 <> Low(Int64));
    if not aFits then
      exit;
    if lInt1 then
      TakeCurrencyType;
    PInt64(@var1^.tcurrency)^ := lRaw1;
  end;

  { the result taken as a real }
  function RealResult: Extended;
  var
    lOk: Boolean;
    lLeft, lRight: Extended;
  begin
    lOk := True;
    lLeft := GetReal(var1, lOk);
    lRight := GetReal(var2, lOk);
    case Cmd of
      otAdd: Result := lLeft + lRight;
      otSub: Result := lLeft - lRight;
      otMul: Result := lLeft * lRight;
    else
      Result := lLeft / lRight;
    end;
  end;

  { An operation that makes a Currency -- +, -, * or / of a Currency and a
    number, or of an integer and a Currency -- before the cases below: False,
    with the error made, past the range of Currency; aDone when the result is
    made here.  The check of a * or a /, or of a real operand, is made on the
    result taken as a real, which can disagree with the exact one within its
    last place of the ends of the range -- about a ten-thousandth, or on
    Win64, where Extended is a Double, about a tenth. }
  function CurrencyResult(out aDone: Boolean): Boolean;
  var
    lFits: Boolean;
    lRaw: Int64;
    lInt: Boolean;
    lDest: Currency;
  begin
    Result := True;
    aDone := False;
    if not ((Cmd in [otAdd, otSub, otMul, otDiv{$IFNDEF PS_DELPHIDIV}, otIntDiv{$ENDIF}]) and
      (((var1.FType.BaseType = btCurrency) and IsIntRealType(var2.FType.BaseType)) or
      (IsIntType(var1.FType.BaseType) and (var2.FType.BaseType = btCurrency)))) then
      exit;
    if CurrencySum(lFits) then
    begin
      aDone := True;
      Result := lFits;
    end else
    begin
      Result := _NarrowToCurrency(lDest, RealResult);
      { an integer left operand past Currency's range would overflow taken into
        a Currency: the result is the one taken as a real }
      if Result and RawOrInt(var1, lRaw, lInt) and lInt and
        ((lRaw > cCurrencyIntMax) or (lRaw < -cCurrencyIntMax)) then
      begin
        TakeCurrencyType;
        var1^.tcurrency := lDest;
        aDone := True;
      end;
    end;
    if not Result then
      MakeError('', ecCustomError, tbtstring(RPS_ConstantOverflow));
  end;

  { aCur, a Currency, against aOther, a Currency or an integer, exactly: -1, 0
    or 1.  An integer past Currency's range is greater or less than every
    Currency, by its sign }
  function CurrencyOrder(aCur, aOther: PIfRVariant): Integer;
  var
    lRaw1, lRaw2: Int64;
    lInt: Boolean;
  begin
    RawOrInt(aCur, lRaw1, lInt);
    RawOrInt(aOther, lRaw2, lInt);
    if lInt and (lRaw2 > cCurrencyIntMax) then
      Result := -1
    else if lInt and (lRaw2 < -cCurrencyIntMax) then
      Result := 1
    else
    begin
      if lInt then
        lRaw2 := lRaw2 * 10000;
      if lRaw1 < lRaw2 then
        Result := -1
      else if lRaw1 > lRaw2 then
        Result := 1
      else
        Result := 0;
    end;
  end;

  { whether aV is a real constant holding a NaN, found by its bits, so that no
    comparison meets it }
  function IsNaNConst(aV: PIfRVariant): Boolean;
  var
    lTop: Word;
    lBits: Int64;
  begin
    case aV.FType.BaseType of
      btSingle:
        Result := (PCardinal(@aV^.tsingle)^ and $7F800000 = $7F800000) and
          (PCardinal(@aV^.tsingle)^ and $007FFFFF <> 0);
      btDouble:
        Result := (PInt64(@aV^.tdouble)^ and $7FF0000000000000 = $7FF0000000000000) and
          (PInt64(@aV^.tdouble)^ and $000FFFFFFFFFFFFF <> 0);
      btExtended:
        begin
          Move(aV^.textended, lBits, SizeOf(lBits));
          Move((PAnsiChar(@aV^.textended) + SizeOf(Extended) - 2)^, lTop, SizeOf(lTop));
          { an 80-bit Extended, or a Double where Extended is one (Win64) }
          if SizeOf(Extended) = 10 then
            Result := (lTop and $7FFF = $7FFF) and (lBits and $7FFFFFFFFFFFFFFF <> 0)
          else
            Result := (lTop and $7FF0 = $7FF0) and (lBits and $000FFFFFFFFFFFFF <> 0);
        end;
    else
      Result := False;
    end;
  end;

  { a comparison with a NaN answers as IEEE 754 says and Delphi 13 folds it,
    only <> True, whatever the compiler that built the engine makes of an
    ordered comparison with one }
  function NaNCompare(out aResult: Boolean): Boolean;
  begin
    Result := (Cmd in [otGreaterEqual, otLessEqual, otGreater, otLess, otEqual, otNotEqual]) and
      (IsNaNConst(var1) or IsNaNConst(var2));
    if Result then
      aResult := Cmd = otNotEqual;
  end;

  { two constants of Boolean types, one of them a ByteBool, WordBool or LongBool: and, or, xor, = and <> take
    their truths, as in Delphi -- folded as integers, the WordBools 256 and 1 (both True) gave False for and }
  function WideBoolConsts: Boolean;
  begin
    Result := (var1.FType <> nil) and (var2.FType <> nil) and IsBoolean(GetTypeCopyLink(var1.FType)) and
      IsBoolean(GetTypeCopyLink(var2.FType)) and ((GetTypeCopyLink(var1.FType) <> FDefaultBoolType) or
      (GetTypeCopyLink(var2.FType) <> FDefaultBoolType));
  end;

  { two integer constants compare by value, an integer constant with a Currency one exactly, as Delphi
    compares constants, and with another real one as reals, as the run time compares them (DoBooleanCalc):
    the cases below read the right operand in the left one's width and sign, and the integer first took the
    real's type -- for a Currency an Extended, which on Win64 is a Double, short of a Currency's digits }
  function NumericCompare(out aResult: Boolean): Boolean;
  var
    lI1, lI2: Int64;
    lHuge1, lHuge2, lOk: Boolean;
    lR1, lR2: Extended;
    lC: Integer;

    { the value, and whether it is a UInt64 past High(Int64) }
    function OrdOf(aV: PIfRVariant; out aHuge: Boolean): Int64;
    begin
      aHuge := False;
      case aV.FType.BaseType of
        btU8: Result := aV^.tu8;
        btS8: Result := aV^.ts8;
        btU16: Result := aV^.tu16;
        btS16: Result := aV^.ts16;
        btU32: Result := aV^.tu32;
        btS32: Result := aV^.ts32;
      {$IFNDEF PS_NOINT64}
        btS64: Result := aV^.ts64;
        btU64:
          begin
            Result := PInt64(@aV^.tu64)^;
            aHuge := Result < 0;
          end;
      {$ENDIF}
      else
        Result := 0;
      end;
    end;

  begin
    Result := False;
    if not (Cmd in [otGreaterEqual, otLessEqual, otGreater, otLess, otEqual, otNotEqual]) or
      not IsIntType(var1.FType.BaseType) then
      exit;
    if IsIntType(var2.FType.BaseType) or (var2.FType.BaseType = btCurrency) then
    begin
      if var2.FType.BaseType = btCurrency then
        lC := -CurrencyOrder(var2, var1)
      else
      begin
        lI1 := OrdOf(var1, lHuge1);
        lI2 := OrdOf(var2, lHuge2);
        if lHuge1 <> lHuge2 then
        begin
          if lHuge1 then
            lC := 1
          else
            lC := -1;
        end else if lI1 < lI2 then
          lC := -1
        else if lI1 > lI2 then
          lC := 1
        else
          lC := 0;
      end;
      case Cmd of
        otGreaterEqual: aResult := lC >= 0;
        otLessEqual: aResult := lC <= 0;
        otGreater: aResult := lC > 0;
        otLess: aResult := lC < 0;
        otNotEqual: aResult := lC <> 0;
      else
        aResult := lC = 0;
      end;
    end else if IsRealType(var2.FType.BaseType) then
    begin
      lI1 := OrdOf(var1, lHuge1);
      lR1 := lI1;
      if lHuge1 then
        lR1 := lR1 + 18446744073709551616.0;
      lOk := True;
      lR2 := GetReal(var2, lOk);
      if not lOk then
        exit;
      case Cmd of
        otGreaterEqual: aResult := lR1 >= lR2;
        otLessEqual: aResult := lR1 <= lR2;
        otGreater: aResult := lR1 > lR2;
        otLess: aResult := lR1 < lR2;
        otNotEqual: aResult := lR1 <> lR2;
      else
        aResult := lR1 = lR2;
      end;
    end else
      exit;
    Result := True;
  end;
{$IFNDEF PS_NOWIDESTRING}

  { an AnsiString or Char constant compared with a wide one compares as a UnicodeString, as the run time
    compares them (DoBooleanCalc): the cases below read the wide one through the ANSI code page }
  function WideCompare(out aResult: Boolean): Boolean;
  var
    lU1, lU2: tbtunicodestring;
    lOk: Boolean;
  begin
    Result := False;
    if not (Cmd in [otGreaterEqual, otLessEqual, otGreater, otLess, otEqual, otNotEqual]) or
      not ((var1.FType.BaseType = btString) or (var1.FType.BaseType = btChar)) or
      not ((var2.FType.BaseType = btWideChar) or (var2.FType.BaseType = btWideString) or
      (var2.FType.BaseType = btUnicodeString)) then
      exit;
    lOk := True;
    lU1 := GetUnicodeString(var1, lOk);
    lU2 := GetUnicodeString(var2, lOk);
    if not lOk then
      exit;
    case Cmd of
      otGreaterEqual: aResult := lU1 >= lU2;
      otLessEqual: aResult := lU1 <= lU2;
      otGreater: aResult := lU1 > lU2;
      otLess: aResult := lU1 < lU2;
      otNotEqual: aResult := lU1 <> lU2;
    else
      aResult := lU1 = lU2;
    end;
    Result := True;
  end;
{$ENDIF}

  { two Currency constants, or a Currency and an integer one, are multiplied and divided as the run
    time does it (DoCalc), the integer in its own type: the cases below read the right one as an
    Extended, which is a Double on Win64.  + and - are CurrencySum's; a comparison is exact, as Delphi
    compares constants }
  function CurrencyCalc: Boolean;
  var
    lB: Boolean;
    lC: Integer;
  begin
    Result := (var1.FType.BaseType = btCurrency) and ((var2.FType.BaseType = btCurrency) or
      (var2.FType.BaseType in [btU8, btS8, btU16, btS16, btU32, btS32{$IFNDEF PS_NOINT64}, btS64, btU64{$ENDIF}])) and
      (Cmd in [otMul, otDiv{$IFNDEF PS_DELPHIDIV}, otIntDiv{$ENDIF}, otGreaterEqual, otLessEqual,
      otGreater, otLess, otEqual, otNotEqual]);
    if not Result then
      exit;
    case Cmd of
      otMul:
        case var2.FType.BaseType of
          btU8: var1^.tcurrency := var1^.tcurrency * var2^.tu8;
          btS8: var1^.tcurrency := var1^.tcurrency * var2^.ts8;
          btU16: var1^.tcurrency := var1^.tcurrency * var2^.tu16;
          btS16: var1^.tcurrency := var1^.tcurrency * var2^.ts16;
          btU32: var1^.tcurrency := var1^.tcurrency * var2^.tu32;
          btS32: var1^.tcurrency := var1^.tcurrency * var2^.ts32;
          {$IFNDEF PS_NOINT64}
          btS64: var1^.tcurrency := var1^.tcurrency * var2^.ts64;
          btU64: var1^.tcurrency := var1^.tcurrency * var2^.tu64;
          {$ENDIF}
        else
          var1^.tcurrency := var1^.tcurrency * var2^.tcurrency;
        end;
      otDiv{$IFNDEF PS_DELPHIDIV}, otIntDiv{$ENDIF}:
        case var2.FType.BaseType of
          btU8: var1^.tcurrency := var1^.tcurrency / var2^.tu8;
          btS8: var1^.tcurrency := var1^.tcurrency / var2^.ts8;
          btU16: var1^.tcurrency := var1^.tcurrency / var2^.tu16;
          btS16: var1^.tcurrency := var1^.tcurrency / var2^.ts16;
          btU32: var1^.tcurrency := var1^.tcurrency / var2^.tu32;
          btS32: var1^.tcurrency := var1^.tcurrency / var2^.ts32;
          {$IFNDEF PS_NOINT64}
          btS64: var1^.tcurrency := var1^.tcurrency / var2^.ts64;
          btU64: var1^.tcurrency := var1^.tcurrency / var2^.tu64;
          {$ENDIF}
        else
          var1^.tcurrency := var1^.tcurrency / var2^.tcurrency;
        end;
    else
      begin
        lC := CurrencyOrder(var1, var2);
        case Cmd of
          otGreaterEqual: lB := lC >= 0;
          otLessEqual: lB := lC <= 0;
          otGreater: lB := lC > 0;
          otLess: lB := lC < 0;
          otNotEqual: lB := lC <> 0;
        else
          lB := lC = 0;
        end;
        ConvertToBoolean(Self, FUseUsedTypes, Var1, lB);
      end;
    end;
  end;

  { two integer constants, the left one a 32- or 64-bit integer and the right
    one a value the left one's type holds: whether + - * div mod -- and /,
    which divides integers here -- is past that type's range; the cases
    below keep the left one's type and wrap.  Delphi refuses such a constant
    where it computes in the left one's type -- the right one's type within
    the left one's, or the right one a literal -- but the least Int64 times
    -1, which it takes as the least Int64, and on Delphi 7, whose UInt64 is
    signed, a UInt64 below 0; where it widens, as for an
    Integer and a Cardinal, or treats an Int64 and a UInt64 as unsigned, the
    result here still keeps the left one's type and is refused too.  The
    least value div or mod -1 is refused, the mod though its remainder is
    0, as Delphi refuses both.  A right operand the left one's type does not
    hold, and a narrower left one, keep the left operand's type as before. }
  function IntegerPastTheRange: Boolean;
  var
    lA, lR, lLow, lHigh, lE: Int64;
    lHugeA, lHugeR: Boolean;
    {$IFNDEF PS_NOINT64}
    lAh, lAl, lRh, lRl, lCross, lPart: Int64;
    {$ENDIF}

    { aV's value, and whether it is a UInt64 past High(Int64), whose bits it
      holds; False for a constant that is no integer }
    function IntOf(aV: PIfRVariant; out aVal: Int64; out aHuge: Boolean): Boolean;
    begin
      Result := True;
      aHuge := False;
      case aV.FType.BaseType of
        btU8: aVal := aV^.tu8;
        btS8: aVal := aV^.ts8;
        btU16: aVal := aV^.tu16;
        btS16: aVal := aV^.ts16;
        btU32: aVal := aV^.tu32;
        btS32: aVal := aV^.ts32;
      {$IFNDEF PS_NOINT64}
        btS64: aVal := aV^.ts64;
        btU64:
          begin
            aVal := PInt64(@aV^.tu64)^;
            aHuge := aVal < 0;
          end;
      {$ENDIF}
      else
        Result := False;
      end;
    end;

    { a <= b, both read as UInt64 }
    function UnsignedAtMost(a, b: Int64): Boolean;
    begin
      Result := (a xor Low(Int64)) <= (b xor Low(Int64));
    end;

  begin
    Result := False;
    if not (Cmd in [otAdd, otSub, otMul, otIntDiv, otMod{$IFNDEF PS_DELPHIDIV}, otDiv{$ENDIF}]) or
      not IntOf(var1, lA, lHugeA) or not IntOf(var2, lR, lHugeR) then
      exit;
    case var1.FType.BaseType of
      btS32, btU32:
        begin
          if var1.FType.BaseType = btS32 then
          begin
            lLow := Low(Longint);
            lHigh := High(Longint);
          end else
          begin
            lLow := 0;
            lHigh := High(Cardinal);
          end;
          if lHugeR or (lR < lLow) or (lR > lHigh) then
            exit;
          case Cmd of
            otAdd: lE := lA + lR;
            otSub: lE := lA - lR;
            otMul:
              { an unsigned product can pass an Int64: compared by a quotient first }
              if (lA > 0) and (lR > 0) and (lR > lHigh div lA) then
              begin
                Result := True;
                exit;
              end else
                lE := lA * lR;
          else
            begin
              { a quotient or remainder: only the least Integer by -1 }
              Result := (lLow < 0) and (lA = lLow) and (lR = -1);
              exit;
            end;
          end;
          Result := (lE < lLow) or (lE > lHigh);
        end;
    {$IFNDEF PS_NOINT64}
      btS64:
        begin
          if lHugeR then
            exit;
          case Cmd of
            otAdd: Result := ((lR > 0) and (lA > High(Int64) - lR)) or ((lR < 0) and (lA < Low(Int64) - lR));
            otSub: Result := ((lR < 0) and (lA > High(Int64) + lR)) or ((lR > 0) and (lA < Low(Int64) + lR));
            otMul:
              if (lA = 0) or (lR = 0) then
                Result := False
              else if lA > 0 then
              begin
                if lR > 0 then
                  Result := lA > High(Int64) div lR
                else
                  Result := lR < Low(Int64) div lA;
              end else if lR > 0 then
                Result := lA < Low(Int64) div lR
              else
                Result := lR < High(Int64) div lA;
          else
            { a quotient or remainder: only the least Int64 by -1 }
            Result := (lA = Low(Int64)) and (lR = -1);
          end;
        end;
      btU64:
        begin
          if (lR < 0) and not lHugeR then
            exit;
          case Cmd of
            otAdd: Result := not UnsignedAtMost(lA, lA + lR);
            otSub: Result := not UnsignedAtMost(lR, lA);
            otMul:
              begin
                { by the 32-bit halves: past 64 bits when both high halves are
                  set, when the cross product passes 32 bits, or when adding
                  it to the low product carries }
                lAh := lA shr 32;
                lAl := lA and $00000000FFFFFFFF;
                lRh := lR shr 32;
                lRl := lR and $00000000FFFFFFFF;
                if (lAh <> 0) and (lRh <> 0) then
                  Result := True
                else
                begin
                  lCross := lAh * lRl + lAl * lRh;
                  if lCross shr 32 <> 0 then
                    Result := True
                  else
                  begin
                    lPart := lAl * lRl;
                    Result := not UnsignedAtMost(lPart, lPart + lCross shl 32);
                  end;
                end;
              end;
          end;
        end;
    {$ENDIF}
    end;
  end;

  { two integer constants are computed in the type two integers are at the run time (IntResultType), as Delphi folds
    them: in the left operand's type Byte(255) + Byte(7) was 6 and 7 + 4000000000 past an Integer }
  procedure WidenIntegers;
  var
    lB1, lB2, lBase: TPSBaseType;
    lValue: Int64;
    lInt: Boolean;
    lType: TPSType;

    function Unsigned(aV: PIfRVariant): TPSBaseType;
    var
      lRaw: Int64;
      lIsInt: Boolean;
    begin
      Result := aV.FType.BaseType;
      if Result in [btS8, btS16, btS32] then
      begin
        RawOrInt(aV, lRaw, lIsInt);
        if lRaw >= 0 then
          Result := btU8;
      end;
    end;

  begin
    if not (Cmd in [otAdd, otSub, otMul, otIntDiv, otMod, otAnd, otOr, otXor, otShl, otShr{$IFNDEF PS_DELPHIDIV}, otDiv{$ENDIF}]) or
      not IsIntType(var1.FType.BaseType) or not IsIntType(var2.FType.BaseType) or
      IsBoolean(GetTypeCopyLink(var1.FType)) then
      exit;
    lB1 := Unsigned(var1);
    if Cmd in [otShl, otShr] then
      lB2 := lB1 { a shift is computed in the left operand's type, the count does not widen it }
    else
      lB2 := Unsigned(var2);
    {$IFNDEF PS_NOUINT64}
    { a negative operand makes a UInt64 a signed one, as in Delphi }
    if (lB1 = btU64) or (lB2 = btU64) then
    begin
      if (lB1 in [btS8, btS16, btS32, btS64]) or (lB2 in [btS8, btS16, btS32, btS64]) then
        lBase := btS64
      else
        lBase := btU64;
    end else
    {$ENDIF}
    {$IFNDEF PS_NOINT64}
    if (lB1 = btS64) or (lB2 = btS64) or
      ((lB1 = btU32) and (lB2 in [btS8, btS16, btS32])) or
      ((lB2 = btU32) and (lB1 in [btS8, btS16, btS32])) then
      lBase := btS64
    else
    {$ENDIF}
    if (lB1 = btU32) or (lB2 = btU32) or
      ((Cmd = otMul) and (lB1 in [btU8, btU16]) and (lB2 in [btU8, btU16])) then
      lBase := btU32
    else
      lBase := btS32;
    if lBase = var1.FType.BaseType then
      exit;
    {$IFNDEF PS_NOUINT64}
    if var1.FType.BaseType = btU64 then
      lValue := PInt64(@var1^.tu64)^ { its bits: RawOrInt stops at High(Int64) }
    else
    {$ENDIF}
    RawOrInt(var1, lValue, lInt);
    lType := FindBaseType(lBase);
    if FUseUsedTypes then
      lType := at2ut(lType);
    InitializeVariant(var1, lType);
    case lBase of
      btS32: var1^.ts32 := lValue;
      btU32: var1^.tu32 := lValue;
      {$IFNDEF PS_NOINT64}
      btS64: var1^.ts64 := lValue;
      {$ENDIF}
      {$IFNDEF PS_NOUINT64}
      btU64: var1^.tu64 := lValue;
      {$ENDIF}
    end;
  end;

  { var1, a real, into a wider real type }
  procedure WidenReal(aType: TPSType);
  var
    lValue: Extended;
    lOk: Boolean;
  begin
    lOk := True;
    lValue := GetReal(var1, lOk);
    if FUseUsedTypes then
      aType := at2ut(aType);
    InitializeVariant(var1, aType);
    if aType.BaseType = btDouble then
      var1^.tdouble := lValue
    else
      var1^.textended := lValue;
  end;

begin
  Result := True;
  lRefused := False;
  try
    if NaNCompare(b) then
    begin
      ConvertToBoolean(Self, FUseUsedTypes, Var1, b);
      exit;
    end;
    if NumericCompare(b){$IFNDEF PS_NOWIDESTRING} or WideCompare(b){$ENDIF} then
    begin
      ConvertToBoolean(Self, FUseUsedTypes, Var1, b);
      exit;
    end;
    if not CurrencyResult(lDone) then
    begin
      Result := False;
      exit;
    end;
    if lDone then
      exit;
    if CurrencyCalc then
      exit;
    WidenIntegers;
    if IntegerPastTheRange then
    begin
      MakeError('', ecCustomError, tbtstring(RPS_ConstantOverflow));
      Result := False;
      exit;
    end;
    if (IsRealType(var2.FType.BaseType) and IsIntType(var1.FType.BaseType)) then
      ConvertToFloat(Self, FUseUsedTypes, var1, var2^.FType)
    else if (var1.FType.BaseType = btSingle) and (var2.FType.BaseType in [btDouble, btExtended]) or
      (var1.FType.BaseType = btDouble) and (var2.FType.BaseType = btExtended) then
      WidenReal(var2^.FType)
    else if (var1.FType.BaseType in [btSingle, btDouble]) and (var2.FType.BaseType = btCurrency) then
      WidenReal(FindBaseType(btExtended));
    case Cmd of
      otAdd:
        begin { + }
          case var1.FType.BaseType of
            btU8: var1^.tu8 := var1^.tu8 + GetUint(Var2, Result);
            btS8: var1^.ts8 := var1^.ts8 + GetInt(Var2, Result);
            btU16: var1^.tu16 := var1^.tu16 + GetUint(Var2, Result);
            btS16: var1^.ts16 := var1^.ts16 + Getint(Var2, Result);
            {btEnum, }btU32: var1^.tu32 := var1^.tu32 + GetUint(Var2, Result);
            btEnum, btS32: var1^.ts32 := var1^.ts32 + Getint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: var1^.ts64 := var1^.ts64 + GetInt64(Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: var1^.tu64 := var1^.tu64 + GetUInt64(Var2, Result); {$ENDIF}
            btSingle: var1^.tsingle := var1^.tsingle + GetReal( Var2, Result);
            btDouble: var1^.tdouble := var1^.tdouble + GetReal( Var2, Result);
            btExtended: var1^.textended := var1^.textended + GetReal( Var2, Result);
            btCurrency: var1^.tcurrency := {$IFDEF FPC_CURRENCY_IS_INT64}_CurrAsReal(var1^.tcurrency){$ELSE}var1^.tcurrency{$ENDIF} + GetReal( Var2, Result);
            btSet:
              begin
                if (var1.FType = var2.FType) then
                begin
                  UniqueString(tbtstring(var1^.tstring));
                  Set_Union(var1.tstring, var2.tstring, TPSSetType(var1.FType).ByteSize);
                end else Result := False;
              end;
            { a wide right operand makes the sum a UnicodeString, as in Delphi and as the run time adds them:
              the AnsiString sum read it through the ANSI code page }
            btChar, btPChar:
              begin
                {$IFNDEF PS_NOWIDESTRING}
                if (var2.FType.BaseType = btWideChar) or (var2.FType.BaseType = btWideString) or
                  (var2.FType.BaseType = btUnicodeString) or (var2.FType.BaseType = btPWideChar) then
                  ConvertToUnicodeString(Self, FUseUsedTypes, var1, GetUnicodeString(Var1, Result)+GetUnicodeString(Var2, Result))
                else
                {$ENDIF}
                ConvertToString(Self, FUseUsedTypes, var1, getstring(Var1, Result)+getstring(Var2, Result));
              end;
            btString:
              {$IFNDEF PS_NOWIDESTRING}
              if (var2.FType.BaseType = btWideChar) or (var2.FType.BaseType = btWideString) or
                (var2.FType.BaseType = btUnicodeString) or (var2.FType.BaseType = btPWideChar) then
                ConvertToUnicodeString(Self, FUseUsedTypes, var1, GetUnicodeString(Var1, Result)+GetUnicodeString(Var2, Result))
              else
              {$ENDIF}
                tbtstring(var1^.tstring) := tbtstring(var1^.tstring) + GetString(Var2, Result);
            btAnsiString, btAnsiChar, btPAnsiChar:
              if Var2.FType.BaseType in [btAnsiChar, btAnsiString, btPAnsiChar] then
              begin
                if Var1.FType.BaseType = btAnsiString then
                  TbtAnsiString(var1^.tstring) := TbtAnsiString(var1^.tstring) + TbtAnsiString(GetString(Var2, Result))
                else
                  ConvertToAnsiString(Self, FUseUsedTypes, var1, TbtAnsiString(getstring(Var1, Result)) + TbtAnsiString(getstring(Var2, Result)));
              end
              else
                {$IFNDEF PS_NOWIDESTRING}
                ConvertToUnicodeString(Self, FUseUsedTypes, var1, GetUnicodeString(Var1, Result)+GetUnicodeString(Var2, Result));
                {$ELSE}
                ConvertToString(Self, FUseUsedTypes, var1, getstring(Var1, Result)+getstring(Var2, Result));
                {$ENDIF}
            {$IFNDEF PS_NOWIDESTRING}
            btwideString: tbtwidestring(var1^.twidestring) := tbtwidestring(var1^.twidestring) + GetWideString(Var2, Result);
            btUnicodeString: tbtunicodestring(var1^.tunistring) := tbtunicodestring(var1^.tunistring) + GetUnicodeString(Var2, Result);
            btWidechar, btPWideChar:
              begin
                ConvertToUnicodeString(Self, FUseUsedTypes, var1, GetUnicodeString(Var1, Result)+GetUnicodeString(Var2, Result));
              end;
            {$ENDIF}
            else Result := False;
          end;
        end;
      otSub:
        begin { - }
          case Var1.FType.BaseType of
            btU8: var1^.tu8 := var1^.tu8 - GetUint(Var2, Result);
            btS8: var1^.ts8 := var1^.ts8 - Getint(Var2, Result);
            btU16: var1^.tu16 := var1^.tu16 - GetUint(Var2, Result);
            btS16: var1^.ts16 := var1^.ts16 - Getint(Var2, Result);
            {btEnum, }btU32: var1^.tu32 := var1^.tu32 - GetUint(Var2, Result);
            btEnum, btS32: var1^.ts32 := var1^.ts32 - Getint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: var1^.ts64 := var1^.ts64 - GetInt64(Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: var1^.tu64 := var1^.tu64 - GetUInt64(Var2, Result); {$ENDIF}
            btSingle: var1^.tsingle := var1^.tsingle - GetReal( Var2, Result);
            btDouble: var1^.tdouble := var1^.tdouble - GetReal(Var2, Result);
            btExtended: var1^.textended := var1^.textended - GetReal(Var2, Result);
            btCurrency: var1^.tcurrency := {$IFDEF FPC_CURRENCY_IS_INT64}_CurrAsReal(var1^.tcurrency){$ELSE}var1^.tcurrency{$ENDIF} - GetReal( Var2, Result);
            btSet:
              begin
                if (var1.FType = var2.FType) then
                begin
                  UniqueString(tbtstring(var1^.tstring));
                  Set_Diff(var1.tstring, var2.tstring, TPSSetType(var1.FType).ByteSize);
                end else Result := False;
              end;
            else Result := False;
          end;
        end;
      otMul:
        begin { * }
          case Var1.FType.BaseType of
            btU8: var1^.tu8 := var1^.tu8 * GetUint(Var2, Result);
            btS8: var1^.ts8 := var1^.ts8 * Getint(Var2, Result);
            btU16: var1^.tu16 := var1^.tu16 * GetUint(Var2, Result);
            btS16: var1^.ts16 := var1^.ts16 * Getint(Var2, Result);
            btU32: var1^.tu32 := var1^.tu32 * GetUint(Var2, Result);
            btS32: var1^.ts32 := var1^.ts32 * Getint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: var1^.ts64 := var1^.ts64 * GetInt64(Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: var1^.tu64 := var1^.tu64 * GetUInt64(Var2, Result); {$ENDIF}
            btSingle: var1^.tsingle := var1^.tsingle * GetReal(Var2, Result);
            btDouble: var1^.tdouble := var1^.tdouble * GetReal(Var2, Result);
            btExtended: var1^.textended := var1^.textended * GetReal( Var2, Result);
            btCurrency: var1^.tcurrency := {$IFDEF FPC_CURRENCY_IS_INT64}_CurrAsReal(var1^.tcurrency){$ELSE}var1^.tcurrency{$ENDIF} * GetReal( Var2, Result);
            btSet:
              begin
                if (var1.FType = var2.FType) then
                begin
                  UniqueString(tbtstring(var1^.tstring));
                  Set_Intersect(var1.tstring, var2.tstring, TPSSetType(var1.FType).ByteSize);
                end else Result := False;
              end;
            else Result := False;
          end;
        end;
{$IFDEF PS_DELPHIDIV}
      otDiv:
        begin { / }
          if IsIntType(var1.FType.BaseType) then
            ConvertToFloat(self, FUseUsedTypes, var1, Self.FindType('EXTENDED'));
          case Var1.FType.BaseType of
            btSingle: var1^.tsingle := var1^.tsingle / GetReal( Var2, Result);
            btDouble: var1^.tdouble := var1^.tdouble / GetReal( Var2, Result);
            btExtended: var1^.textended := var1^.textended / GetReal( Var2, Result);
            btCurrency: var1^.tcurrency := var1^.tcurrency / GetReal( Var2, Result);
            else Result := False;
          end;
        end;
      otIntDiv:
        begin { / }
          case Var1.FType.BaseType of
            { a 64-bit divisor is not narrowed, as for a 32-bit dividend }
            btU8:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.tu8 := var1^.tu8 div var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.tu8 := var1^.tu8 div var2^.tu64
              { a signed divisor makes the division signed, as in Delphi }
              else if var2.FType.BaseType in [btS8, btS16, btS32] then
                var1^.tu8 := Int64(var1^.tu8) div Getint(Var2, Result)
              else
              {$ENDIF}
                var1^.tu8 := var1^.tu8 div GetUint(Var2, Result);
            btS8:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.ts8 := var1^.ts8 div var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.ts8 := var1^.ts8 div var2^.tu64
              { a Cardinal divisor makes the division 64-bit, as in Delphi }
              else if var2.FType.BaseType = btU32 then
                var1^.ts8 := Int64(var1^.ts8) div GetUint(Var2, Result)
              else
              {$ENDIF}
                var1^.ts8 := var1^.ts8 div Getint(Var2, Result);
            btU16:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.tu16 := var1^.tu16 div var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.tu16 := var1^.tu16 div var2^.tu64
              { a signed divisor makes the division signed, as in Delphi }
              else if var2.FType.BaseType in [btS8, btS16, btS32] then
                var1^.tu16 := Int64(var1^.tu16) div Getint(Var2, Result)
              else
              {$ENDIF}
                var1^.tu16 := var1^.tu16 div GetUint(Var2, Result);
            btS16:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.ts16 := var1^.ts16 div var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.ts16 := var1^.ts16 div var2^.tu64
              { a Cardinal divisor makes the division 64-bit, as in Delphi }
              else if var2.FType.BaseType = btU32 then
                var1^.ts16 := Int64(var1^.ts16) div GetUint(Var2, Result)
              else
              {$ENDIF}
                var1^.ts16 := var1^.ts16 div Getint(Var2, Result);
            { a 64-bit divisor is not narrowed, as the run time divides (DoCalc) }
            btU32:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.tu32 := var1^.tu32 div var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.tu32 := var1^.tu32 div var2^.tu64
              { a signed divisor makes the division signed, as in Delphi }
              else if var2.FType.BaseType in [btS8, btS16, btS32] then
                var1^.tu32 := Int64(var1^.tu32) div Getint(Var2, Result)
              else
              {$ENDIF}
                var1^.tu32 := var1^.tu32 div GetUint(Var2, Result);
            btS32:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.ts32 := var1^.ts32 div var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.ts32 := var1^.ts32 div var2^.tu64
              { a Cardinal divisor makes the division 64-bit, as in Delphi }
              else if var2.FType.BaseType = btU32 then
                var1^.ts32 := Int64(var1^.ts32) div GetUint(Var2, Result)
              else
              {$ENDIF}
                var1^.ts32 := var1^.ts32 div Getint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: var1^.ts64 := var1^.ts64 div GetInt64(Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: var1^.tu64 := var1^.tu64 div GetUInt64(Var2, Result); {$ENDIF}
            else Result := False;
          end;
        end;
{$ELSE}
      otDiv, otIntDiv:
        begin { / }
          case Var1.FType.BaseType of
            { a 64-bit divisor is not narrowed, as for a 32-bit dividend }
            btU8:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.tu8 := var1^.tu8 div var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.tu8 := var1^.tu8 div var2^.tu64
              { a signed divisor makes the division signed, as in Delphi }
              else if var2.FType.BaseType in [btS8, btS16, btS32] then
                var1^.tu8 := Int64(var1^.tu8) div Getint(Var2, Result)
              else
              {$ENDIF}
                var1^.tu8 := var1^.tu8 div GetUint(Var2, Result);
            btS8:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.ts8 := var1^.ts8 div var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.ts8 := var1^.ts8 div var2^.tu64
              { a Cardinal divisor makes the division 64-bit, as in Delphi }
              else if var2.FType.BaseType = btU32 then
                var1^.ts8 := Int64(var1^.ts8) div GetUint(Var2, Result)
              else
              {$ENDIF}
                var1^.ts8 := var1^.ts8 div Getint(Var2, Result);
            btU16:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.tu16 := var1^.tu16 div var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.tu16 := var1^.tu16 div var2^.tu64
              { a signed divisor makes the division signed, as in Delphi }
              else if var2.FType.BaseType in [btS8, btS16, btS32] then
                var1^.tu16 := Int64(var1^.tu16) div Getint(Var2, Result)
              else
              {$ENDIF}
                var1^.tu16 := var1^.tu16 div GetUint(Var2, Result);
            btS16:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.ts16 := var1^.ts16 div var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.ts16 := var1^.ts16 div var2^.tu64
              { a Cardinal divisor makes the division 64-bit, as in Delphi }
              else if var2.FType.BaseType = btU32 then
                var1^.ts16 := Int64(var1^.ts16) div GetUint(Var2, Result)
              else
              {$ENDIF}
                var1^.ts16 := var1^.ts16 div Getint(Var2, Result);
            { a 64-bit divisor is not narrowed, as the run time divides (DoCalc) }
            btU32:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.tu32 := var1^.tu32 div var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.tu32 := var1^.tu32 div var2^.tu64
              { a signed divisor makes the division signed, as in Delphi }
              else if var2.FType.BaseType in [btS8, btS16, btS32] then
                var1^.tu32 := Int64(var1^.tu32) div Getint(Var2, Result)
              else
              {$ENDIF}
                var1^.tu32 := var1^.tu32 div GetUint(Var2, Result);
            btS32:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.ts32 := var1^.ts32 div var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.ts32 := var1^.ts32 div var2^.tu64
              { a Cardinal divisor makes the division 64-bit, as in Delphi }
              else if var2.FType.BaseType = btU32 then
                var1^.ts32 := Int64(var1^.ts32) div GetUint(Var2, Result)
              else
              {$ENDIF}
                var1^.ts32 := var1^.ts32 div Getint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: var1^.ts64 := var1^.ts64 div GetInt64(Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: var1^.tu64 := var1^.tu64 div GetUInt64(Var2, Result); {$ENDIF}
            btSingle: var1^.tsingle := var1^.tsingle / GetReal( Var2, Result);
            btDouble: var1^.tdouble := var1^.tdouble / GetReal( Var2, Result);
            btExtended: var1^.textended := var1^.textended / GetReal( Var2, Result);
            btCurrency: var1^.tcurrency := var1^.tcurrency / GetReal( Var2, Result);
            else Result := False;
          end;
        end;
{$ENDIF}
      otMod:
        begin { MOD }
          case Var1.FType.BaseType of
            { a 64-bit divisor is not narrowed, as for a 32-bit dividend }
            btU8:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.tu8 := var1^.tu8 mod var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.tu8 := var1^.tu8 mod var2^.tu64
              { a signed divisor makes the division signed, as in Delphi }
              else if var2.FType.BaseType in [btS8, btS16, btS32] then
                var1^.tu8 := Int64(var1^.tu8) mod Getint(Var2, Result)
              else
              {$ENDIF}
                var1^.tu8 := var1^.tu8 mod GetUint(Var2, Result);
            btS8:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.ts8 := var1^.ts8 mod var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.ts8 := var1^.ts8 mod var2^.tu64
              { a Cardinal divisor makes the division 64-bit, as in Delphi }
              else if var2.FType.BaseType = btU32 then
                var1^.ts8 := Int64(var1^.ts8) mod GetUint(Var2, Result)
              else
              {$ENDIF}
                var1^.ts8 := var1^.ts8 mod Getint(Var2, Result);
            btU16:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.tu16 := var1^.tu16 mod var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.tu16 := var1^.tu16 mod var2^.tu64
              { a signed divisor makes the division signed, as in Delphi }
              else if var2.FType.BaseType in [btS8, btS16, btS32] then
                var1^.tu16 := Int64(var1^.tu16) mod Getint(Var2, Result)
              else
              {$ENDIF}
                var1^.tu16 := var1^.tu16 mod GetUint(Var2, Result);
            btS16:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.ts16 := var1^.ts16 mod var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.ts16 := var1^.ts16 mod var2^.tu64
              { a Cardinal divisor makes the division 64-bit, as in Delphi }
              else if var2.FType.BaseType = btU32 then
                var1^.ts16 := Int64(var1^.ts16) mod GetUint(Var2, Result)
              else
              {$ENDIF}
                var1^.ts16 := var1^.ts16 mod Getint(Var2, Result);
            { a 64-bit divisor is not narrowed, as the run time divides (DoCalc) }
            btU32:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.tu32 := var1^.tu32 mod var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.tu32 := var1^.tu32 mod var2^.tu64
              { a signed divisor makes the division signed, as in Delphi }
              else if var2.FType.BaseType in [btS8, btS16, btS32] then
                var1^.tu32 := Int64(var1^.tu32) mod Getint(Var2, Result)
              else
              {$ENDIF}
                var1^.tu32 := var1^.tu32 mod GetUint(Var2, Result);
            btS32:
              {$IFNDEF PS_NOINT64}
              if var2.FType.BaseType = btS64 then
                var1^.ts32 := var1^.ts32 mod var2^.ts64
              else if var2.FType.BaseType = btU64 then
                var1^.ts32 := var1^.ts32 mod var2^.tu64
              { a Cardinal divisor makes the division 64-bit, as in Delphi }
              else if var2.FType.BaseType = btU32 then
                var1^.ts32 := Int64(var1^.ts32) mod GetUint(Var2, Result)
              else
              {$ENDIF}
                var1^.ts32 := var1^.ts32 mod Getint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: var1^.ts64 := var1^.ts64 mod GetInt64(Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: var1^.tu64 := var1^.tu64 mod GetUInt64(Var2, Result); {$ENDIF}
            else Result := False;
          end;
        end;
      otshl:
        begin { SHL }
          case Var1.FType.BaseType of
            btU8: var1^.tu8 := var1^.tu8 shl GetUint(Var2, Result);
            btS8: var1^.ts8 := var1^.ts8 shl Getint(Var2, Result);
            btU16: var1^.tu16 := var1^.tu16 shl GetUint(Var2, Result);
            btS16: var1^.ts16 := var1^.ts16 shl Getint(Var2, Result);
            btU32: var1^.tu32 := var1^.tu32 shl GetUint(Var2, Result);
            btS32: var1^.ts32 := var1^.ts32 shl Getint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: var1^.ts64 := var1^.ts64 shl GetInt64(Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: var1^.tu64 := var1^.tu64 shl GetUInt64(Var2, Result); {$ENDIF}
            else Result := False;
          end;
        end;
      otshr:
        begin { SHR }
          case Var1.FType.BaseType of
            btU8: var1^.tu8 := var1^.tu8 shr GetUint(Var2, Result);
            btS8: var1^.ts8 := var1^.ts8 shr Getint(Var2, Result);
            btU16: var1^.tu16 := var1^.tu16 shr GetUint(Var2, Result);
            btS16: var1^.ts16 := var1^.ts16 shr Getint(Var2, Result);
            btU32: var1^.tu32 := var1^.tu32 shr GetUint(Var2, Result);
            btS32: var1^.ts32 := var1^.ts32 shr Getint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: var1^.ts64 := var1^.ts64 shr GetInt64( Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: var1^.tu64 := var1^.tu64 shr GetUInt64( Var2, Result); {$ENDIF}
            else Result := False;
          end;
        end;
      otAnd:
        begin { AND }
          case Var1.FType.BaseType of
            btU8: var1^.tu8 := var1^.tu8 and GetUint(Var2, Result);
            btS8: var1^.ts8 := var1^.ts8 and Getint(Var2, Result);
            btU16: var1^.tu16 := var1^.tu16 and GetUint(Var2, Result);
            btS16: var1^.ts16 := var1^.ts16 and Getint(Var2, Result);
            btU32: var1^.tu32 := var1^.tu32 and GetUint(Var2, Result);
            btS32: var1^.ts32 := var1^.ts32 and Getint(Var2, Result);
            btEnum:
              if WideBoolConsts then
                var1^.ts32 := Ord((var1^.ts32 <> 0) and (Getint(Var2, Result) <> 0))
              else
                var1^.ts32 := var1^.ts32 and Getint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: var1^.ts64 := var1^.ts64 and GetInt64(Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: var1^.tu64 := var1^.tu64 and GetUInt64(Var2, Result); {$ENDIF}
            else Result := False;
          end;
        end;
      otor:
        begin { OR }
          case Var1.FType.BaseType of
            btU8: var1^.tu8 := var1^.tu8 or GetUint(Var2, Result);
            btS8: var1^.ts8 := var1^.ts8 or Getint(Var2, Result);
            btU16: var1^.tu16 := var1^.tu16 or GetUint(Var2, Result);
            btS16: var1^.ts16 := var1^.ts16 or Getint(Var2, Result);
            btU32: var1^.tu32 := var1^.tu32 or GetUint(Var2, Result);
            btS32: var1^.ts32 := var1^.ts32 or Getint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: var1^.ts64 := var1^.ts64 or GetInt64(Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: var1^.tu64 := var1^.tu64 or GetUInt64(Var2, Result); {$ENDIF}
            btEnum:
              if WideBoolConsts then
                var1^.ts32 := Ord((var1^.ts32 <> 0) or (Getint(Var2, Result) <> 0))
              else
                var1^.ts32 := var1^.ts32 or Getint(Var2, Result);
            else Result := False;
          end;
        end;
      otxor:
        begin { XOR }
          case Var1.FType.BaseType of
            btU8: var1^.tu8 := var1^.tu8 xor GetUint(Var2, Result);
            btS8: var1^.ts8 := var1^.ts8 xor Getint(Var2, Result);
            btU16: var1^.tu16 := var1^.tu16 xor GetUint(Var2, Result);
            btS16: var1^.ts16 := var1^.ts16 xor Getint(Var2, Result);
            btU32: var1^.tu32 := var1^.tu32 xor GetUint(Var2, Result);
            btS32: var1^.ts32 := var1^.ts32 xor Getint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: var1^.ts64 := var1^.ts64 xor GetInt64(Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: var1^.tu64 := var1^.tu64 xor GetUInt64(Var2, Result); {$ENDIF}
            btEnum:
              if WideBoolConsts then
                var1^.ts32 := Ord((var1^.ts32 <> 0) xor (Getint(Var2, Result) <> 0))
              else
                var1^.ts32 := var1^.ts32 xor Getint(Var2, Result);
            else Result := False;
          end;
        end;
      otGreaterEqual:
        begin { >= }
          case Var1.FType.BaseType of
            btU8: b := var1^.tu8 >= GetUint(Var2, Result);
            btS8: b := var1^.ts8 >= Getint(Var2, Result);
            btU16: b := var1^.tu16 >= GetUint(Var2, Result);
            btS16: b := var1^.ts16 >= Getint(Var2, Result);
            btU32: b := var1^.tu32 >= GetUint(Var2, Result);
            btS32: b := var1^.ts32 >= Getint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: b := var1^.ts64 >= GetInt64(Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: b := var1^.tu64 >= GetUInt64(Var2, Result); {$ENDIF}
            btEnum:
              if var1.FType = var2.FType then
                b := var1^.ts32 >= Getint(Var2, Result)
              else
                Result := False;
            btSingle: b := var1^.tsingle >= GetReal( Var2, Result);
            btDouble: b := var1^.tdouble >= GetReal( Var2, Result);
            btExtended: b := var1^.textended >= GetReal( Var2, Result);
            btCurrency: b := var1^.tcurrency >= GetReal( Var2, Result);
            btString: b := tbtstring(var1^.tstring) >= GetString(var2, Result);
            btAnsiString: b := tbtstring(TbtAnsiString(var1^.tstring)) >= GetString(var2, Result);
            btChar, btAnsiChar: b := var1^.tchar >= GetString(var2, Result);
            {$IFNDEF PS_NOWIDESTRING}
            btWideString: b := tbtWideString(var1^.twidestring) >= GetWideString(var2, Result);
            btUnicodeString: b := tbtUnicodeString(var1^.tunistring) >= GetUnicodeString(var2, Result);
            btWideChar: b := var1^.twidechar >= GetUnicodeString(var2, Result);
            {$ENDIF}            
            btSet:
              begin
                if (var1.FType = var2.FType) then
                begin
                  Set_Subset(var2.tstring, var1.tstring, TPSSetType(var1.FType).ByteSize, b);
                end else Result := False;
              end;
          else
            Result := False;
          end;
          if Result then
            ConvertToBoolean(Self, FUseUsedTypes, Var1, b);
        end;
      otLessEqual:
        begin { <= }
          case Var1.FType.BaseType of
            btU8: b := var1^.tu8 <= GetUint(Var2, Result);
            btS8: b := var1^.ts8 <= Getint(Var2, Result);
            btU16: b := var1^.tu16 <= GetUint(Var2, Result);
            btS16: b := var1^.ts16 <= Getint(Var2, Result);
            btU32: b := var1^.tu32 <= GetUint(Var2, Result);
            btS32: b := var1^.ts32 <= Getint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: b := var1^.ts64 <= GetInt64(Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: b := var1^.tu64 <= GetUInt64(Var2, Result); {$ENDIF}
            btEnum:
              if var1.FType = var2.FType then
                b := var1^.ts32 <= Getint(Var2, Result)
              else
                Result := False;
            btSingle: b := var1^.tsingle <= GetReal( Var2, Result);
            btDouble: b := var1^.tdouble <= GetReal( Var2, Result);
            btExtended: b := var1^.textended <= GetReal( Var2, Result);
            btCurrency: b := var1^.tcurrency <= GetReal( Var2, Result);
            btString: b := tbtstring(var1^.tstring) <= GetString(var2, Result);
            btAnsiString: b := tbtstring(TbtAnsiString(var1^.tstring)) <= GetString(var2, Result);
            btChar, btAnsiChar: b := var1^.tchar <= GetString(var2, Result);
            {$IFNDEF PS_NOWIDESTRING}
            btWideString: b := tbtWideString(var1^.twidestring) <= GetWideString(var2, Result);
            btUnicodeString: b := tbtUnicodeString(var1^.tunistring) <= GetUnicodeString(var2, Result);
            btWideChar: b := var1^.twidechar <= GetUnicodeString(var2, Result);
            {$ENDIF}
            btSet:
              begin
                if (var1.FType = var2.FType) then
                begin
                  Set_Subset(var1.tstring, var2.tstring, TPSSetType(var1.FType).ByteSize, b);
                end else Result := False;
              end;
          else
            Result := False;
          end;
          if Result then
            ConvertToBoolean(Self, FUseUsedTypes, Var1, b);
        end;
      otGreater:
        begin { > }
          case Var1.FType.BaseType of
            btU8: b := var1^.tu8 > GetUint(Var2, Result);
            btS8: b := var1^.ts8 > Getint(Var2, Result);
            btU16: b := var1^.tu16 > GetUint(Var2, Result);
            btS16: b := var1^.ts16 > Getint(Var2, Result);
            btU32: b := var1^.tu32 > GetUint(Var2, Result);
            btS32: b := var1^.ts32 > Getint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: b := var1^.ts64 > GetInt64(Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: b := var1^.tu64 > GetUInt64(Var2, Result); {$ENDIF}
            btEnum:
              if var1.FType = var2.FType then
                b := var1^.ts32 > Getint(Var2, Result)
              else
                Result := False;
            btSingle: b := var1^.tsingle > GetReal( Var2, Result);
            btDouble: b := var1^.tdouble > GetReal( Var2, Result);
            btExtended: b := var1^.textended > GetReal( Var2, Result);
            btCurrency: b := var1^.tcurrency > GetReal( Var2, Result);
            btString: b := tbtstring(var1^.tstring) > GetString(var2, Result);
            btAnsiString: b := tbtstring(TbtAnsiString(var1^.tstring)) > GetString(var2, Result);
            btChar, btAnsiChar: b := var1^.tchar > GetString(var2, Result);
            {$IFNDEF PS_NOWIDESTRING}
            btWideString: b := tbtWideString(var1^.twidestring) > GetWideString(var2, Result);
            btUnicodeString: b := tbtUnicodeString(var1^.tunistring) > GetUnicodeString(var2, Result);
            btWideChar: b := var1^.twidechar > GetUnicodeString(var2, Result);
            {$ENDIF}
          else
            Result := False;
          end;
          if Result then
            ConvertToBoolean(Self, FUseUsedTypes, Var1, b);
        end;
      otLess:
        begin { < }
          case Var1.FType.BaseType of
            btU8: b := var1^.tu8 < GetUint(Var2, Result);
            btS8: b := var1^.ts8 < Getint(Var2, Result);
            btU16: b := var1^.tu16 < GetUint(Var2, Result);
            btS16: b := var1^.ts16 < Getint(Var2, Result);
            btU32: b := var1^.tu32 < GetUint(Var2, Result);
            btS32: b := var1^.ts32 < Getint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: b := var1^.ts64 < GetInt64(Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: b := var1^.tu64 < GetUInt64(Var2, Result); {$ENDIF}
            btEnum:
              if var1.FType = var2.FType then
                b := var1^.ts32 < Getint(Var2, Result)
              else
                Result := False;
            btSingle: b := var1^.tsingle < GetReal( Var2, Result);
            btDouble: b := var1^.tdouble < GetReal( Var2, Result);
            btExtended: b := var1^.textended < GetReal( Var2, Result);
            btCurrency: b := var1^.tcurrency < GetReal( Var2, Result);
            btString: b := tbtstring(var1^.tstring) < GetString(var2, Result);
            btAnsiString: b := tbtstring(TbtAnsiString(var1^.tstring)) < GetString(var2, Result);
            btChar, btAnsiChar: b := var1^.tchar < GetString(var2, Result);
            {$IFNDEF PS_NOWIDESTRING}
            btWideString: b := tbtWideString(var1^.twidestring) < GetWideString(var2, Result);
            btUnicodeString: b := tbtUnicodeString(var1^.tunistring) < GetUnicodeString(var2, Result);
            btWideChar: b := var1^.twidechar < GetUnicodeString(var2, Result);
            {$ENDIF}
          else
            Result := False;
          end;
          if Result then
            ConvertToBoolean(Self, FUseUsedTypes, Var1, b);
        end;
      otNotEqual:
        begin { <> }
          case Var1.FType.BaseType of
            btU8: b := var1^.tu8 <> GetUint(Var2, Result);
            btS8: b := var1^.ts8 <> Getint(Var2, Result);
            btU16: b := var1^.tu16 <> GetUint(Var2, Result);
            btS16: b := var1^.ts16 <> Getint(Var2, Result);
            btU32: b := var1^.tu32 <> GetUint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: b := var1^.ts64 <> GetInt64(Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: b := var1^.tu64 <> GetUInt64(Var2, Result); {$ENDIF}            
            btS32: b := var1^.ts32 <> Getint(Var2, Result);
            btSingle: b := var1^.tsingle <> GetReal( Var2, Result);
            btDouble: b := var1^.tdouble <> GetReal( Var2, Result);
            btExtended: b := var1^.textended <> GetReal( Var2, Result);
            btCurrency: b := var1^.tcurrency <> GetReal( Var2, Result);
            btEnum:
              if WideBoolConsts then
                b := (var1^.ts32 <> 0) <> (Getint(Var2, Result) <> 0)
              else
                b := var1^.ts32 <> Getint(Var2, Result);
            btString: b := tbtstring(var1^.tstring) <> GetString(var2, Result);
            btAnsiString: b := tbtstring(TbtAnsiString(var1^.tstring)) <> GetString(var2, Result);
            btChar, btAnsiChar: b := var1^.tchar <> GetString(var2, Result);
            {$IFNDEF PS_NOWIDESTRING}
            btWideString: b := tbtWideString(var1^.twidestring) <> GetWideString(var2, Result);
            btUnicodeString: b := tbtUnicodeString(var1^.tunistring) <> GetUnicodeString(var2, Result);
            btWideChar: b := var1^.twidechar <> GetUnicodeString(var2, Result);
            {$ENDIF}
            btSet:
              begin
                if (var1.FType = var2.FType) then
                begin
                  Set_Equal(var1.tstring, var2.tstring, TPSSetType(var1.FType).GetByteSize, b);
                  b := not b;
                end else Result := False;
              end;
          else
            Result := False;
          end;
          if Result then
            ConvertToBoolean(Self, FUseUsedTypes, Var1, b);
        end;
      otEqual:
        begin { = }
          case Var1.FType.BaseType of
            btU8: b := var1^.tu8 = GetUint(Var2, Result);
            btS8: b := var1^.ts8 = Getint(Var2, Result);
            btU16: b := var1^.tu16 = GetUint(Var2, Result);
            btS16: b := var1^.ts16 = Getint(Var2, Result);
            btU32: b := var1^.tu32 = GetUint(Var2, Result);
            btS32: b := var1^.ts32 = Getint(Var2, Result);
            {$IFNDEF PS_NOINT64}btS64: b := var1^.ts64 = GetInt64(Var2, Result); {$ENDIF}
            {$IFNDEF PS_NOUINT64}btU64: b := var1^.tu64 = GetUInt64(Var2, Result); {$ENDIF}            
            btSingle: b := var1^.tsingle = GetReal( Var2, Result);
            btDouble: b := var1^.tdouble = GetReal( Var2, Result);
            btExtended: b := var1^.textended = GetReal( Var2, Result);
            btCurrency: b := var1^.tcurrency = GetReal( Var2, Result);
            btEnum:
              if WideBoolConsts then
                b := (var1^.ts32 <> 0) = (Getint(Var2, Result) <> 0)
              else
                b := var1^.ts32 = Getint(Var2, Result);
            btString: b := tbtstring(var1^.tstring) = GetString(var2, Result);
            btAnsiString: b := tbtstring(TbtAnsiString(var1^.tstring)) = GetString(var2, Result);
            btChar, btAnsiChar: b := var1^.tchar = GetString(var2, Result);
            {$IFNDEF PS_NOWIDESTRING}
            btWideString: b := tbtWideString(var1^.twidestring) = GetWideString(var2, Result);
            btUnicodeString: b := tbtUnicodeString(var1^.tunistring) = GetUnicodeString(var2, Result);
            btWideChar: b := var1^.twidechar = GetUnicodeString(var2, Result);
            {$ENDIF}
            btSet:
              begin
                if (var1.FType = var2.FType) then
                begin
                  Set_Equal(var1.tstring, var2.tstring, TPSSetType(var1.FType).ByteSize, b);
                end else Result := False;
              end;
          else
            Result := False;
          end;
          if Result then
            ConvertToBoolean(Self, FUseUsedTypes, Var1, b);
        end;
      otIn:
        begin
          if (var2.Ftype.BaseType = btset) and ((TPSSetType(var2.Ftype).SetType = Var1.FType) or
            // consistent with GetResultType: any char against a char set,
            // any int against a byte set (ord-based)
            ((Var1.FType.BaseType in [btChar, btAnsiChar{$IFNDEF PS_NOWIDESTRING}, btWideChar{$ENDIF}]) and
             (TPSSetType(var2.Ftype).SetType.BaseType in [btChar, btAnsiChar])) or
            (IsIntType(Var1.FType.BaseType) and (TPSSetType(var2.Ftype).SetType.BaseType = btU8))) then
          begin
            Set_membership(GetUint(var1, result), var2.tstring, b);
            ConvertToBoolean(Self, FUseUsedTypes, Var1, b);
          end else Result := False;
          if Result then
            ConvertToBoolean(Self, FUseUsedTypes, Var1, b);
        end;
      else
        Result := False;
    end;
  except
    on E: EDivByZero do
    begin
      Result := False;
      MakeError('', ecDivideByZero, '');
      lRefused := True;
    end;
    on E: EZeroDivide do
    begin
      Result := False;
      MakeError('', ecDivideByZero, '');
      lRefused := True;
    end;
    on E: EMathError do
    begin
      Result := False;
      MakeError('', ecMathError, tbtstring(e.Message));
      lRefused := True;
    end;
    on E: Exception do
    begin
      Result := False;
      MakeError('', ecInternalError, tbtstring(E.Message));
      lRefused := True;
    end;
  end;
  { left after the handler: Delphi XE3 to XE5 for Win64 keep the exception object of a handler left by a jump }
  if lRefused then
    Exit;
  if not Result then
  begin
    with MakeError('', ecTypeMismatch, '') do
    begin
      FPosition := Pos;
      FRow := Row;
      FCol := Col;
    end;
  end;
end;

function TPSPascalCompiler.IsDuplicate(const s: tbtString; const check: TPSDuplicCheck): Boolean;
var
  h, l: Longint;
  x: TPSProcedure;
begin
  h := MakeHash(s);
  if dcTypes in Check then
  for l := FTypes.Count - 1 downto 0 do
  begin
    if (TPSType(FTypes.Data[l]).NameHash = h) and
      (TPSType(FTypes.Data[l]).Name = s) then
    begin
      Result := True;
      exit;
    end;
  end;

  if dcProcs in Check then
  for l := FProcs.Count - 1 downto 0 do
  begin
    x := FProcs.Data[l];
    if x.ClassType = TPSInternalProcedure then
    begin
      if (h = TPSInternalProcedure(x).NameHash) and (s = TPSInternalProcedure(x).Name) then
      begin
        Result := True;
        exit;
      end;
    end
    else
    begin
      if (TPSExternalProcedure(x).RegProc.NameHash = h) and
        (TPSExternalProcedure(x).RegProc.Name = s) then
      begin
        Result := True;
        exit;
      end;
    end;
  end;
  if dcVars in Check then
  for l := FVars.Count - 1 downto 0 do
  begin
    if (TPSVar(FVars.Data[l]).NameHash = h) and
      (TPSVar(FVars.Data[l]).Name = s) then
    begin
      Result := True;
      exit;
    end;
  end;
  if dcConsts in Check then
  for l := FConstants.Count -1 downto 0 do
  begin
    if (TPSConstant(FConstants.Data[l]).NameHash = h) and
      (TPSConstant(FConstants.Data[l]).Name = s) then
    begin
      Result := TRue;
      exit;
    end;
  end;
  Result := False;
end;

procedure ClearRecSubVals(RecSubVals: TPSList);
var
  I: Longint;
begin
  for I := 0 to RecSubVals.Count - 1 do
    TPSRecordFieldTypeDef(RecSubVals[I]).Free;
  RecSubVals.Free;
end;

{ Whether the upper-case name aName is one of the names in aList, each written
  as declared and followed by a '|' }
function _NameInList(const aName, aList: tbtString): Boolean;
var
  lRest : tbtString;
  lBar  : Longint;
begin
  Result := False;
  lRest := aList;
  lBar := Pos(tbtchar('|'), lRest);
  while lBar > 0 do begin
    if FastUppercase(Copy(lRest, 1, lBar - 1)) = aName then begin
      Result := True;
      Exit;
    end;
    Delete(lRest, 1, lBar);
    lBar := Pos(tbtchar('|'), lRest);
  end;
end;

{$IFDEF PS_USESSUPPORT}
{ Whether a constant, a variable or a routine -- a script's own or an external
  one -- the module aModule declares is named aName (upper case) }
function _DeclaredInModule(aCompiler : TPSPascalCompiler;
                     const aName     : tbtString;
                     const aModule   : tbtString)
                                     : Boolean;
var
  lHash : Longint;
  lIdx  : Longint;
  lProc : TPSProcedure;
begin
  Result := True;
  lHash := MakeHash(aName);
  for lIdx := 0 to Pred(aCompiler.FConstants.Count) do
    if (TPSConstant(aCompiler.FConstants.Data[lIdx]).NameHash = lHash) and
       (TPSConstant(aCompiler.FConstants.Data[lIdx]).Name = aName) and
       (TPSConstant(aCompiler.FConstants.Data[lIdx]).DeclareUnit = aModule) then
      Exit;
  for lIdx := 0 to Pred(aCompiler.FVars.Count) do
    if (TPSVar(aCompiler.FVars.Data[lIdx]).NameHash = lHash) and
       (TPSVar(aCompiler.FVars.Data[lIdx]).Name = aName) and
       (TPSVar(aCompiler.FVars.Data[lIdx]).DeclareUnit = aModule) then
      Exit;
  for lIdx := 0 to Pred(aCompiler.FProcs.Count) do begin
    lProc := aCompiler.FProcs.Data[lIdx];
    if (lProc is TPSInternalProcedure) and
       (TPSInternalProcedure(lProc).NameHash = lHash) and
       (TPSInternalProcedure(lProc).Name = aName) and
       (TPSInternalProcedure(lProc).DeclareUnit = aModule) then
      Exit;
    if (lProc is TPSExternalProcedure) and
       (TPSExternalProcedure(lProc).RegProc.NameHash = lHash) and
       (TPSExternalProcedure(lProc).RegProc.Name = aName) and
       (TPSExternalProcedure(lProc).DeclareUnit = aModule) then
      Exit;
  end;
  Result := False;
end;

{ Whether a type the module aModule declares is named aName (upper case) }
function _TypeDeclaredInModule(aCompiler : TPSPascalCompiler;
                         const aName     : tbtString;
                         const aModule   : tbtString)
                                         : Boolean;
var
  lHash : Longint;
  lIdx  : Longint;
begin
  Result := True;
  lHash := MakeHash(aName);
  for lIdx := 0 to Pred(aCompiler.FTypes.Count) do
    if (TPSType(aCompiler.FTypes.Data[lIdx]).NameHash = lHash) and
       (TPSType(aCompiler.FTypes.Data[lIdx]).Name = aName) and
       (TPSType(aCompiler.FTypes.Data[lIdx]).DeclareUnit = aModule) then
      Exit;
  Result := False;
end;

{ How near the module aModule, which declares a name, is to the module being
  compiled, as Delphi's scopes are: its own highest; then each unit its uses
  clause names, the one named last nearest; then the host -- System, and
  outside the main script the module '' of a host's variables; lowest, 0, a
  module it reaches only through another unit or not at all }
function _ScopeRank(aCompiler : TPSPascalCompiler;
              const aModule   : tbtString)
                              : Longint;
var
  lModule : tbtString;
  lIdx    : Longint;
begin
  lModule := FastUppercase(aModule);
  if lModule = FastUppercase(aCompiler.fModule) then
    Result := MaxInt
  else if (lModule = '') or (lModule = 'SYSTEM') then
    Result := 1
  else begin
    lIdx := -1;
    if Assigned(aCompiler.fUnit) then
      lIdx := aCompiler.fUnit.UsesIndex(lModule);
    if lIdx >= 0 then
      Result := lIdx + 2
    else
      Result := 0;
  end;
end;
{$ENDIF}

{ The constant named aName (upper case) of the nearest scope that declares one
  the module being compiled can see -- the oldest of equally near ones -- and
  its scope rank in aRank; nil and -1 where there is none }
function _NearestConstant(aCompiler : TPSPascalCompiler;
                    const aName     : tbtString;
                      out aRank     : Longint)
                                    : TPSConstant;
var
  lHash  : Longint;
  lIdx   : Longint;
  lConst : TPSConstant;
  lRank  : Longint;
begin
  Result := nil;
  aRank := -1;
  lHash := MakeHash(aName);
  for lIdx := 0 to Pred(aCompiler.FConstants.Count) do begin
    lConst := aCompiler.FConstants.Data[lIdx];
    if (lConst.NameHash = lHash) and (lConst.Name = aName)
       {$IFDEF PS_USESSUPPORT} and aCompiler.IsInLocalUnitList(lConst.DeclareUnit){$ENDIF} then begin
      lRank := {$IFDEF PS_USESSUPPORT}_ScopeRank(aCompiler, lConst.DeclareUnit){$ELSE}0{$ENDIF};
      { of two of one rank the one registered later, as a unit later in Delphi's uses hides an earlier one's
        (StdCtrls' ssHorizontal of TScrollStyle after Classes' of TShiftStateItem), and as a host routine
        registered twice is its later declaration }
      if lRank >= aRank then begin
        Result := lConst;
        aRank := lRank;
      end;
    end;
  end;
end;

{ The scope rank of the type FindType finds under the name aName (upper case);
  -1 where none has it }
function _TypeRank(aCompiler : TPSPascalCompiler;
             const aName     : tbtString)
                             : Longint;
var
  lHash : Longint;
  lIdx  : Longint;
  lType : TPSType;
begin
  lHash := MakeHash(aName);
  for lIdx := Pred(aCompiler.FTypes.Count) downto 0 do begin
    lType := aCompiler.FTypes.Data[lIdx];
    if (lType.NameHash = lHash) and (lType.Name = aName) then begin
      Result := {$IFDEF PS_USESSUPPORT}_ScopeRank(aCompiler, lType.DeclareUnit){$ELSE}0{$ENDIF};
      Exit;
    end;
  end;
  Result := -1;
end;

{ The scope rank of the routine FindProc finds under the name aName (upper
  case), without adding a host's routine to the script; -1 where none has it }
function _ProcRank(aCompiler : TPSPascalCompiler;
             const aName     : tbtString)
                             : Longint;
var
  lNumber  : Cardinal;
  lRegProc : TPSRegProc;
  lProc    : TPSProcedure;
begin
  Result := -1;
  _LocateProc(aCompiler, aName, lNumber, lRegProc);
  if lNumber <> InvalidVal then begin
    lProc := aCompiler.FProcs.Data[lNumber];
    if lProc.ClassType = TPSInternalProcedure then
      Result := {$IFDEF PS_USESSUPPORT}_ScopeRank(aCompiler, TPSInternalProcedure(lProc).DeclareUnit){$ELSE}0{$ENDIF}
    else
      Result := {$IFDEF PS_USESSUPPORT}_ScopeRank(aCompiler, TPSExternalProcedure(lProc).DeclareUnit){$ELSE}0{$ENDIF};
  end else if Assigned(lRegProc) then
    Result := {$IFDEF PS_USESSUPPORT}_ScopeRank(aCompiler, lRegProc.DeclareUnit){$ELSE}0{$ENDIF};
end;

{ The scope rank of the nearest declaration of the name aName (upper case),
  whatever its kind; -1 where nothing declares it.  A variable the module
  being compiled cannot see ranks lowest, where it decides nothing. }
function _NearestRank(aCompiler : TPSPascalCompiler;
                const aName     : tbtString)
                                : Longint;
var
  lHash : Longint;
  lIdx  : Longint;
  lVar  : TPSVar;
  lRank : Longint;
begin
  _NearestConstant(aCompiler, aName, Result);
  lHash := MakeHash(aName);
  for lIdx := 0 to Pred(aCompiler.FVars.Count) do begin
    lVar := aCompiler.FVars.Data[lIdx];
    if (lVar.NameHash = lHash) and (lVar.Name = aName) then begin
      lRank := {$IFDEF PS_USESSUPPORT}_ScopeRank(aCompiler, lVar.DeclareUnit){$ELSE}0{$ENDIF};
      if lRank > Result then
        Result := lRank;
    end;
  end;
  lRank := _TypeRank(aCompiler, aName);
  if lRank > Result then
    Result := lRank;
  lRank := _ProcRank(aCompiler, aName);
  if lRank > Result then
    Result := lRank;
end;

{ Whether the routine aProc, where it is not nil, has a parameter or a local
  named aName (upper case) }
function _LocalOrParamNamed(      aProc : TPSInternalProcedure;
                           const aName : tbtString)
                                       : Boolean;
var
  lHash : Longint;
  lIdx  : Longint;
begin
  Result := True;
  if aProc <> nil then begin
    lHash := MakeHash(aName);
    for lIdx := 0 to Pred(aProc.ProcVars.Count) do
      if (PIFPSProcVar(aProc.ProcVars.Data[lIdx]).NameHash = lHash) and
         (PIFPSProcVar(aProc.ProcVars.Data[lIdx]).Name = aName) then
        Exit;
    for lIdx := 0 to Pred(aProc.FDecl.ParamCount) do
      if aProc.FDecl.Params[lIdx].Name = aName then
        Exit;
  end;
  Result := False;
end;

function TPSPascalCompiler.NameIsDeclared(aProc: TPSInternalProcedure; const aName: tbtString): Boolean;
var
  lHash : Longint;
  lIdx  : Longint;
  lRank : Longint;
  lProc : TPSProcedure;
begin
  Result := True;
  lHash := MakeHash(aName);
  if _LocalOrParamNamed(aProc, aName) then
    Exit;
  if _NearestConstant(Self, aName, lRank) <> nil then
    Exit;
  for lIdx := 0 to Pred(FVars.Count) do
    if (TPSVar(FVars.Data[lIdx]).NameHash = lHash) and (TPSVar(FVars.Data[lIdx]).Name = aName)
       {$IFDEF PS_USESSUPPORT} and IsInLocalUnitList(TPSVar(FVars.Data[lIdx]).DeclareUnit){$ENDIF} then
      Exit;
  for lIdx := 0 to Pred(FTypes.Count) do
    if (TPSType(FTypes.Data[lIdx]).NameHash = lHash) and (TPSType(FTypes.Data[lIdx]).Name = aName)
       {$IFDEF PS_USESSUPPORT} and IsInLocalUnitList(TPSType(FTypes.Data[lIdx]).DeclareUnit){$ENDIF} then
      Exit;
  for lIdx := 0 to Pred(FProcs.Count) do begin
    lProc := FProcs.Data[lIdx];
    if (lProc.ClassType = TPSInternalProcedure) and
       (TPSInternalProcedure(lProc).NameHash = lHash) and (TPSInternalProcedure(lProc).Name = aName)
       {$IFDEF PS_USESSUPPORT} and IsInLocalUnitList(TPSInternalProcedure(lProc).DeclareUnit){$ENDIF} then
      Exit;
    if (lProc.ClassType = TPSExternalProcedure) and
       (TPSExternalProcedure(lProc).RegProc.NameHash = lHash) and (TPSExternalProcedure(lProc).RegProc.Name = aName)
       {$IFDEF PS_USESSUPPORT} and IsInLocalUnitList(TPSExternalProcedure(lProc).DeclareUnit){$ENDIF} then
      Exit;
  end;
  Result := False;
end;

function TPSPascalCompiler.ReadTypeAddProcedure(const Name: tbtString; FParser: TPSPascalParser; Silent : Boolean = False): TPSType;
var
  IsFunction: Boolean;
  VNames: tbtString;
  modifier: TPSParameterMode;
  lConst: Boolean;
  Decl: TPSParametersDecl;
  VCType: TPSType;
begin
  if FParser.CurrTokenId = CSTII_Function then
    IsFunction := True
  else
    IsFunction := False;
  Decl := TPSParametersDecl.Create;
  try
    FParser.Next;
    if FParser.CurrTokenId = CSTI_OpenRound then
    begin
      FParser.Next;
      if FParser.CurrTokenId <> CSTI_CloseRound then
      begin
        while True do
        begin
          lConst := False;
          if FParser.CurrTokenId = CSTII_Const then
          begin
            Modifier := pmIn;
            lConst := True;
            FParser.Next;
          end else
          if FParser.CurrTokenId = CSTII_Out then
          begin
            Modifier := pmOut;
            FParser.Next;
          end else
          if FParser.CurrTokenId = CSTII_Var then
          begin
            modifier := pmInOut;
            FParser.Next;
          end
          else
            modifier := pmIn;
          if FParser.CurrTokenId <> CSTI_Identifier then
          begin
            Result := nil;
            if ( FParser = Self.FParser ) AND NOT Silent then
            MakeError('', ecIdentifierExpected, '');
            exit;
          end;
          if _ParamRepeated(Decl, FParser.GetToken, '') then
          begin
            Result := nil;
            if ( FParser = Self.FParser ) AND NOT Silent then
              MakeError('', ecDuplicateIdentifier, FParser.OriginalToken);
            exit;
          end;
          VNames := FParser.OriginalToken + '|';
          FParser.Next;
          while FParser.CurrTokenId = CSTI_Comma do
          begin
            FParser.Next;
            if FParser.CurrTokenId <> CSTI_Identifier then
            begin
              Result := nil;
              if ( FParser = Self.FParser ) AND NOT Silent then
              MakeError('', ecIdentifierExpected, '');
              exit;
            end;
            if _ParamRepeated(Decl, FParser.GetToken, VNames) then
            begin
              Result := nil;
              if ( FParser = Self.FParser ) AND NOT Silent then
                MakeError('', ecDuplicateIdentifier, FParser.OriginalToken);
              exit;
            end;
            VNames := VNames + FParser.GetToken + '|';
            FParser.Next;
          end;
          if FParser.CurrTokenId <> CSTI_Colon then
          begin
            Result := nil;
            if ( FParser = Self.FParser ) AND NOT Silent then
              MakeError('', ecColonExpected, '');
            exit;
          end;
          FParser.Next;
          if FParser.CurrTokenId <> CSTI_Identifier then
          begin
            Result := nil;
            if ( FParser = Self.FParser ) AND NOT Silent then
            MakeError('', ecIdentifierExpected, '');
            exit;
          end;
          VCType := FindType(FParser.GetToken);
          if VCType = nil then
          begin
            if ( FParser = Self.FParser ) AND NOT Silent then
            MakeError('', ecUnknownIdentifier, FParser.OriginalToken);
            Result := nil;
            exit;
          end;
          while Pos(tbtchar('|'), VNames) > 0 do
          begin
            with Decl.AddParam do
            begin
              Mode := modifier;
              IsConst := lConst;
              OrgName := copy(VNames, 1, Pos(tbtchar('|'), VNames) - 1);
              FType := VCType;
            end;
            Delete(VNames, 1, Pos(tbtchar('|'), VNames));
          end;
          FParser.Next;
          if FParser.CurrTokenId = CSTI_CloseRound then
            break;
          if FParser.CurrTokenId <> CSTI_Semicolon then
          begin
            if ( FParser = Self.FParser ) AND NOT Silent then
            MakeError('', ecSemicolonExpected, '');
            Result := nil;
            exit;
          end;
          FParser.Next;
        end; {while}
      end; {if}
      FParser.Next;
      end; {if}
      if IsFunction then
      begin
        if FParser.CurrTokenId <> CSTI_Colon then
        begin
          if ( FParser = Self.FParser ) AND NOT Silent then
          MakeError('', ecColonExpected, '');
          Result := nil;
          exit;
        end;
      FParser.Next;
      if FParser.CurrTokenId <> CSTI_Identifier then
      begin
        Result := nil;
        if ( FParser = Self.FParser ) AND NOT Silent then
        MakeError('', ecIdentifierExpected, '');
        exit;
      end;
      VCType := self.FindType(FParser.GetToken);
      if VCType = nil then
      begin
        if ( FParser = Self.FParser ) AND NOT Silent then
        MakeError('', ecUnknownIdentifier, FParser.OriginalToken);
        Result := nil;
        exit;
      end;
      FParser.Next;
    end
    else
      VCType := nil;
    Decl.Result := VcType;
    VCType := TPSProceduralType.Create;
    VCType.Name := FastUppercase(Name);
    VCType.OriginalName := Name;
    VCType.BaseType := btProcPtr;
    {$IFDEF PS_USESSUPPORT}
    VCType.DeclareUnit:=fModule;
    {$ENDIF}
    VCType.DeclarePos := FParser.CurrTokenPos;
    VCType.DeclareRow := FParser.Row;
    VCType.DeclareCol := FParser.Col;
    TPSProceduralType(VCType).ProcDef.Assign(Decl);
    if Assigned(FOnAddType) then
      FOnAddType(Self, VCType);
    FTypes.Add(VCType);
    Result := VCType;
  finally
    Decl.Free;
  end;
end; {ReadTypeAddProcedure}


{ A static array's bound as the run time keeps it, a Longint: False for a value
  of no integer type, or outside a Longint's range }
{ the enumeration Low or High is asked about: the one a type literal names (Low(TE)), or the type of the
  value; nil for anything else, and for ByteBool, WordBool and LongBool, enumerations here whose
  HighValue only sets their size }
function _LowHighEnum(aValType: TPSType; aVal: TPSValue): TPSEnumType;
var
  lType: TPSType;
begin
  Result := nil;
  lType := aValType;
  if (lType <> nil) and (lType.BaseType = btType) and (aVal is TPSValueData) and (TPSValueData(aVal).Data <> nil) then
    lType := TPSValueData(aVal).Data.ttype;
  if lType = nil then
    Exit;
  if lType.BaseType = btTypeCopy then
    lType := TPSTypeLink(lType).LinkTypeNo;
  if (lType is TPSEnumType) and (lType.Name <> 'BYTEBOOL') and (lType.Name <> 'WORDBOOL') and (lType.Name <> 'LONGBOOL') then
    Result := TPSEnumType(lType);
end;

{ the member aName of enumeration aEnum: the constant aName of that type, or TE.aName of a scoped one }
function _EnumMember(aSelf: TPSPascalCompiler; aEnum: TPSType; const aName: tbtString): TPSConstant;
var
  i: Longint;
  lName, lScoped: tbtString;
begin
  lName := FastUpperCase(aName);
  lScoped := aEnum.Name + '.' + lName;
  for i := Longint(aSelf.FConstants.Count) - 1 downto 0 do
  begin
    Result := TPSConstant(aSelf.FConstants[i]);
    if (Result.Value <> nil) and (Result.Value.FType = aEnum) and ((Result.Name = lName) or (Result.Name = lScoped)) then
      Exit;
  end;
  Result := nil;
end;

{ the host's routine of the name aName (upper case), used or not; nil where there is none }
function _RegProcOf(aSelf: TPSPascalCompiler; const aName: tbtString): TPSRegProc;
var
  lNo: Cardinal;
begin
  _LocateProc(aSelf, aName, lNo, Result);
  if (Result = nil) and (lNo <> InvalidVal) and (TPSProcedure(aSelf.FProcs[lNo]) is TPSExternalProcedure) then
    Result := TPSExternalProcedure(aSelf.FProcs[lNo]).RegProc;
end;

{ the member aName (upper case) of type aType, as a host declares one (AddDelphiFunction's class function
  TPath.Combine and function TRect.Width, AddClassProperty, AddTypeProperty): the name of its routine,
  TPATH.COMBINE, whose setter, if any, is TPATH.COMBINE@; a class's may be an ancestor's, an alias's is its
  original's. aSelfType: the type a member of a value takes as Self, nil for a static one. '' where the type
  has no member of that name }
function _TypeMember(aSelf: TPSPascalCompiler; aType: TPSType; const aName: tbtString; out aSelfType: TPSType): tbtString;
var
  lCl: TPSCompileTimeClass;
  lReg: TPSRegProc;
begin
  { most names a with's subject is asked about are none: those leave here }
  Result := '';
  aSelfType := nil;
  if (aType = nil) or (Pos('|' + aName + '|', aSelf.FMemberNames) = 0) then
    Exit;
  aType := aSelf.GetTypeCopyLink(aType);
  lCl := nil;
  if aType is TPSClassType then
    lCl := TPSClassType(aType).Cl;
  repeat
    if lCl <> nil then
      Result := lCl.FClassName + '.' + aName
    else
      Result := aType.Name + '.' + aName;
    lReg := _RegProcOf(aSelf, Result);
    if lReg = nil then
      lReg := _RegProcOf(aSelf, Result + '@');
    if lReg <> nil then
    begin
      aSelfType := lReg.SelfType;
      Exit;
    end;
    if lCl <> nil then
      lCl := lCl.FInheritsFrom;
  until lCl = nil;
  Result := '';
end;

{ the type whose members a value aVal of type aType has: a constant's of a string or a character type are
  string's or Char's, as Delphi types its literals (one here has the run time's string type) }
function _MemberType(aSelf: TPSPascalCompiler; aVal: TPSValue; aType: TPSType): TPSType;
begin
  Result := nil;
  if (aVal is TPSValueData) and (aType <> nil) then
    case aType.BaseType of
      btString, btAnsiString{$IFNDEF PS_NOWIDESTRING}, btWideString, btUnicodeString{$ENDIF}:
        Result := aSelf.FindType('STRING');
      btChar, btAnsiChar{$IFNDEF PS_NOWIDESTRING}, btWideChar{$ENDIF}:
        Result := aSelf.FindType('CHAR');
    end;
  if Result = nil then
    Result := aType;
end;

function _HasTypeMember(aSelf: TPSPascalCompiler; aType: TPSType; const aName: tbtString): Boolean;
var
  lSelfType: TPSType;
begin
  Result := _TypeMember(aSelf, aType, aName, lSelfType) <> '';
end;

function _StaticArrayBound(aValue: PIfRVariant; out aBound: Longint): Boolean;
begin
  Result := True;
  aBound := 0;
  case aValue.FType.BaseType of
    btU8:
      aBound := aValue.tu8;
    btS8:
      aBound := aValue.ts8;
    btU16:
      aBound := aValue.tu16;
    btS16:
      aBound := aValue.ts16;
    btU32:
      if aValue.tu32 <= Cardinal(High(Longint)) then
        aBound := aValue.tu32
      else
        Result := False;
    btS32:
      aBound := aValue.ts32;
    btEnum:
      aBound := aValue.ts32;
    {$IFNDEF PS_NOINT64}
    btS64:
      if (aValue.ts64 >= Low(Longint)) and (aValue.ts64 <= High(Longint)) then
        aBound := aValue.ts64
      else
        Result := False;
    { a shift rather than a comparison: Delphi 7's 64-bit unsigned type is signed }
    btU64:
      if (aValue.tu64 shr 31) = 0 then
        aBound := aValue.tu64
      else
        Result := False;
    {$ENDIF}
  else
    Result := False;
  end;
end;

function TPSPascalCompiler.ReadType(const Name: tbtString; FParser: TPSPascalParser; Silent : Boolean = False): TPSType; // InvalidVal = Invalid
var
  VarType: TPSType;
  FArrayStart, FArrayLength: Longint;

  function SetArrayAsEnumType: Boolean;
  begin
    if VarType.BaseType <> btEnum then
      begin
      result := False;
      Exit;
      end;

    FArrayStart := TPSEnumType(VarType).LowValue;
    FArrayLength := TPSEnumType(VarType).HighOrd - TPSEnumType(VarType).LowValue + 1;
    Result := True;
  end;

var
  TypeNo: TPSType;
  h, l: Longint;
  FieldName,fieldorgname,s: tbtString;
  RecSubVals: TPSList;
//  FArrayStart, FArrayLength: Longint;
  lLength: Int64;
  lPacked: Boolean;
  rvv: PIFPSRecordFieldTypeDef;
  p, p2: TPSType;
  tempf: PIfRVariant;
  lNext: Int64;
  lValue, lLow, lHigh: Longint;
  lScoped: Boolean;
  lMemberName: tbtString;
  lPos, lRow, lCol: Cardinal;
  lDesc: TPSRecordVariants;
  lVariant: Boolean;
  lState: TPSPascalParserStateData;
{$IFNDEF PS_NOINTERFACES}
  InheritedFrom: tbtString;
  Guid: TGUID;
  Intf: TPSInterface;
  lGuidRefused: Boolean;
{$ENDIF}

  procedure Emit(aValue: Longint);
  begin
    SetLength(lDesc, Length(lDesc) + 1);
    lDesc[High(lDesc)] := aValue;
  end;

  procedure Refuse(aError: TPSPascalCompilerErrorType; const aParam: tbtString);
  begin
    if (FParser = Self.FParser) and not Silent then
      MakeError('', aError, aParam);
  end;

  { a field of a variant part holds nothing the run time finalizes, as Delphi refuses it (E2154): no string,
    Variant, dynamic array or interface; here no PChar either, which owns its text, no Pointer and no
    procedural type, which are no plain addresses }
  function VariantSafe(aType: TPSType): Boolean;
  var
    i: Longint;
  begin
    Result := True;
    aType := GetTypeCopyLink(aType);
    case aType.BaseType of
      btU8, btS8, btU16, btS16, btU32, btS32, btSingle, btDouble, btExtended, btCurrency, btChar, btAnsiChar,
      btEnum, btSet, btClass{$IFNDEF PS_NOINT64}, btS64{$ENDIF}{$IFNDEF PS_NOUINT64}, btU64{$ENDIF}
      {$IFNDEF PS_NOWIDESTRING}, btWideChar{$ENDIF}: ;
      btStaticArray:
        Result := VariantSafe(TPSArrayType(aType).ArrayTypeNo);
      btRecord:
        for i := 0 to TPSRecordType(aType).RecValCount - 1 do
          if not VariantSafe(TPSRecordType(aType).RecVal(i).FType) then
          begin
            Result := False;
            Exit;
          end;
    else
      Result := False;
    end;
  end;

  { the field name at the parser is not one of the record's yet, also of another arm (Delphi: E2004); else
    refused at the name }
  function NameFree: Boolean;
  var
    i, lHash: Longint;
  begin
    Result := False;
    lHash := MakeHash(FParser.GetToken);
    for i := 0 to RecSubVals.Count - 1 do
      if (PIFPSRecordFieldTypeDef(RecSubVals[i]).FieldNameHash = lHash) and
        (PIFPSRecordFieldTypeDef(RecSubVals[i]).FieldName = FParser.GetToken) then
      begin
        Refuse(ecDuplicateIdentifier, FParser.OriginalToken);
        Exit;
      end;
    Result := True;
  end;

  procedure AddField(const aOrgName: tbtString; aType: TPSType);
  var
    lField: PIFPSRecordFieldTypeDef;
  begin
    lField := TPSRecordFieldTypeDef.Create;
    lField.FieldOrgName := aOrgName;
    lField.FType := aType;
    RecSubVals.Add(lField);
  end;

  { a field list, Name[, Name]: Type; ..., up to the record's end or, in an arm of a variant part (aArm), up
    to its closing parenthesis; a variant part may end it, case [Tag:] Type of Label[, Label]: (field list);
    ... . Its structure goes to lDesc (TPSRecordType.Variants) }
  function ReadFieldList(aArm: Boolean): Boolean;
  var
    lAt, lCount, lArmsAt, lArms, lOrd: Longint;
    lNames, lOrg, lTypeName, lLabels: tbtString;
    lType, lTag: TPSType;
    lLabel: PIfRVariant;
    lEnd: TPSPasToken;
  begin
    Result := False;
    if aArm then
      lEnd := CSTI_CloseRound
    else
      lEnd := CSTII_End;
    lAt := Length(lDesc);
    Emit(0);
    Emit(0);
    lCount := 0;
    while FParser.CurrTokenId <> lEnd do
    begin
      if FParser.CurrTokenId = CSTII_Case then
      begin
        lVariant := True;
        lDesc[lAt + 1] := 1;
        FParser.Next;
        if FParser.CurrTokenId <> CSTI_Identifier then
        begin
          Refuse(ecIdentifierExpected, '');
          Exit;
        end;
        { a tag is a field of its own, before the arms }
        lOrg := '';
        lTypeName := FParser.GetToken;
        FParser.StateSave(lState, pslFull);
        FParser.Next;
        if FParser.CurrTokenId = CSTI_Colon then
        begin
          FParser.StateRestore(lState);
          if not NameFree then
            Exit;
          lOrg := FParser.OriginalToken;
          FParser.Next;
          FParser.Next;
          if FParser.CurrTokenId <> CSTI_Identifier then
          begin
            Refuse(ecIdentifierExpected, '');
            Exit;
          end;
          lTypeName := FParser.GetToken;
          FParser.Next;
        end;
        lTag := FindType(lTypeName);
        if lTag = nil then
        begin
          Refuse(ecUnknownType, lTypeName);
          Exit;
        end;
        lTag := GetTypeCopyLink(lTag);
        if not (IsIntType(lTag.BaseType) or IsCharType(lTag.BaseType) or (lTag.BaseType = btEnum)) then
        begin
          Refuse(ecCustomError, 'Ordinal type required');
          Exit;
        end;
        if lOrg <> '' then
        begin
          AddField(lOrg, lTag);
          Emit(1);
        end else
          Emit(0);
        if FParser.CurrTokenId <> CSTII_Of then
        begin
          Refuse(ecOfExpected, '');
          Exit;
        end;
        FParser.Next;
        lArmsAt := Length(lDesc);
        Emit(0);
        lArms := 0;
        lLabels := '|';
        while FParser.CurrTokenId <> lEnd do
        begin
          { the labels: constants of the tag's type, each once (Delphi: E2027) }
          repeat
            lLabel := ReadConstant(FParser, CSTI_Colon);
            if lLabel = nil then
              Exit;
            if not ((IsIntType(lTag.BaseType) and IsIntType(lLabel.FType.BaseType)) or
              (IsCharType(lTag.BaseType) and IsCharType(lLabel.FType.BaseType)) or
              ((lTag.BaseType = btEnum) and (GetTypeCopyLink(lLabel.FType) = lTag))) then
            begin
              DisposeVariant(lLabel);
              Refuse(ecTypeMismatch, '');
              Exit;
            end;
            if _StaticArrayBound(lLabel, lOrd) then
            begin
              if Pos('|' + IntToStr(lOrd) + '|', lLabels) > 0 then
              begin
                DisposeVariant(lLabel);
                Refuse(ecCustomError, 'Duplicate tag value');
                Exit;
              end;
              lLabels := lLabels + IntToStr(lOrd) + '|';
            end;
            DisposeVariant(lLabel);
            if FParser.CurrTokenId <> CSTI_Comma then
              Break;
            FParser.Next;
          until False;
          if FParser.CurrTokenId <> CSTI_Colon then
          begin
            Refuse(ecColonExpected, '');
            Exit;
          end;
          FParser.Next;
          if FParser.CurrTokenId <> CSTI_OpenRound then
          begin
            Refuse(ecOpenRoundExpected, '');
            Exit;
          end;
          FParser.Next;
          if not ReadFieldList(True) then
            Exit;
          FParser.Next; { its closing parenthesis }
          Inc(lArms);
          if FParser.CurrTokenId = CSTI_Semicolon then
            FParser.Next
          else if FParser.CurrTokenId <> lEnd then
          begin
            Refuse(ecSemicolonExpected, '');
            Exit;
          end;
        end;
        lDesc[lArmsAt] := lArms;
        Break;
      end;
      { Name[, Name]: Type; a name repeated in its own list is refused, as one repeated from a list before it
        is, both at the name, which the message names }
      lNames := '';
      repeat
        if FParser.CurrTokenId <> CSTI_Identifier then
        begin
          Refuse(ecIdentifierExpected, '');
          Exit;
        end;
        if _NameInList(FParser.GetToken, lNames) then
        begin
          Refuse(ecDuplicateIdentifier, FParser.OriginalToken);
          Exit;
        end;
        if not NameFree then
          Exit;
        lNames := lNames + FParser.OriginalToken + '|';
        FParser.Next;
        if FParser.CurrTokenID = CSTI_Colon then
          Break;
        if FParser.CurrTokenID <> CSTI_Comma then
        begin
          Refuse(ecColonExpected, '');
          Exit;
        end;
        FParser.Next;
      until False;
      FParser.Next;
      lType := ReadType('', FParser);
      if lType = nil then
        Exit;
      lType := GetTypeCopyLink(lType);
      if aArm and not VariantSafe(lType) then
      begin
        Refuse(ecCustomError, 'Type ''' + lType.OriginalName + ''' needs finalization - not allowed in variant record');
        Exit;
      end;
      { in an arm the last field needs no semicolon, (a: Integer) }
      if FParser.CurrTokenId = CSTI_Semicolon then
        FParser.Next
      else if not aArm or (FParser.CurrTokenId <> lEnd) then
      begin
        Refuse(ecSemicolonExpected, '');
        Exit;
      end;
      while Pos(tbtchar('|'), lNames) > 0 do
      begin
        AddField(Copy(lNames, 1, Pos(tbtchar('|'), lNames) - 1), lType);
        Delete(lNames, 1, Pos(tbtchar('|'), lNames));
        Inc(lCount);
      end;
    end;
    { a record without fields is refused, as ever }
    if not aArm and (RecSubVals.Count = 0) then
    begin
      Refuse(ecIdentifierExpected, '');
      Exit;
    end;
    lDesc[lAt] := lCount;
    Result := True;
  end;

begin
  { issue #246: Delphi's 'packed' before structured type declarations. A
    record lays its fields out one after the other then, otherwise each on
    its alignment, as Delphi does; arrays and sets have no gaps either way }
  lPacked := (FParser.CurrTokenID = CSTI_Identifier) and (FParser.GetToken = 'PACKED');
  if lPacked then
  begin
    FParser.Next;
    if not ((FParser.CurrTokenId = CSTII_Record) or (FParser.CurrTokenId = CSTII_Array) or
      (FParser.CurrTokenId = CSTII_Set)) then
    begin
      if NOT Silent then
        MakeError('', ecIdentifierExpected, '');
      Result := nil;
      Exit;
    end;
  end;
  if (FParser.CurrTokenID = CSTII_Function) or (FParser.CurrTokenID = CSTII_Procedure) then
  begin
     Result := ReadTypeAddProcedure(Name, FParser, Silent);
     Exit;
  end else if FParser.CurrTokenId = CSTII_Set then
  begin
    FParser.Next;
    if FParser.CurrTokenId <> CSTII_Of then
    begin
      if NOT Silent then
        MakeError('', ecOfExpected, '');
      Result := nil;
      Exit;
    end;
    FParser.Next;
    if FParser.CurrTokenID <> CSTI_Identifier then
    begin
      if NOT Silent then
        MakeError('', ecIdentifierExpected, '');
      Result := nil;
      exit;
    end;
    TypeNo := FindType(FParser.GetToken);
    if TypeNo = nil then
    begin
      if NOT Silent then
        MakeError('', ecUnknownIdentifier, FParser.OriginalToken);
      Result := nil;
      exit;
    end;
    if (TypeNo.BaseType = btEnum) and (GetTypeCopyLink(TypeNo) is TPSEnumType) and
      ((TPSEnumType(GetTypeCopyLink(TypeNo)).LowValue < 0) or (TPSEnumType(GetTypeCopyLink(TypeNo)).HighOrd > 255) or
       (TPSEnumType(GetTypeCopyLink(TypeNo)).LowValue >= 8)) then
    begin
      { Delphi: E2028, at most 256 elements, each 0..255; a Low from 8 on Delphi lays out from
        byte Low div 8, which a set here cannot }
      if NOT Silent then
        MakeError('', ecTypeMismatch, '');
      Result := nil;
      exit;
    end;
    if (TypeNo.BaseType = btEnum) or (TypeNo.BaseType = btChar) or (TypeNo.BaseType = btAnsiChar) or (TypeNo.BaseType = btU8) then
    begin
      FParser.Next;
      p2 := TPSSetType.Create;
      p2.Name := FastUppercase(Name);
      p2.OriginalName := Name;
      p2.BaseType := btSet;
      {$IFDEF PS_USESSUPPORT}
      p2.DeclareUnit:=fModule;
      {$ENDIF}
      p2.DeclarePos := FParser.CurrTokenPos;
      p2.DeclareRow := FParser.Row;
      p2.DeclareCol := FParser.Col;
      TPSSetType(p2).SetType := TypeNo;
      if Assigned(FOnAddType) then
        FOnAddType(Self, p2);
      FTypes.Add(p2);
      Result := p2;
    end else
    begin
      if NOT Silent then
        MakeError('', ecTypeMismatch, '');
      Result := nil;
    end;
    exit;
  end else if FParser.CurrTokenId = CSTI_OpenRound then
  begin
    FParser.Next;
    { a member without a value is the one before plus 1, the first 0; a value is a constant
      expression of Integer range, members before it included, and may repeat one, as in
      Delphi.  Under $SCOPEDENUMS ON (or ScopedEnums of a host) a member is the constant
      TE.x only }
    lNext := 0;
    lLow := High(Longint);
    lHigh := Low(Longint);
    lScoped := (FScopedEnums or FParser.ScopedEnums) and (Name <> '');
    P2 := TPSEnumType.Create;
    if FParser.MinEnumSize > FMinEnumSize then
      TPSEnumType(p2).MinSize := FParser.MinEnumSize
    else
      TPSEnumType(p2).MinSize := FMinEnumSize;
    P2.Name := FastUppercase(Name);
    p2.OriginalName := Name;
    p2.BaseType := btEnum;
    {$IFDEF PS_USESSUPPORT}
    p2.DeclareUnit:=fModule;
    {$ENDIF}
    p2.DeclarePos := FParser.CurrTokenPos;
    p2.DeclareRow := FParser.Row;
    p2.DeclareCol := FParser.Col;
    if Assigned(FOnAddType) then
      FOnAddType(Self, p2);
    FTypes.Add(p2);

    repeat
      if FParser.CurrTokenId <> CSTI_Identifier then
      begin
        if ( FParser = Self.FParser ) AND NOT Silent then
        MakeError('', ecIdentifierExpected, '');
        Result := nil;
        exit;
      end;
      s := FParser.OriginalToken;
      { a member of a script's enumeration is a constant of its module, refused
        where a constant, a variable or a routine of that module -- a member
        before it included -- has the name; a name of another module, the
        host's included, may be declared again, and a host's own declaration
        keeps the types-only check.  A scoped one only clashes with a member
        of its own type }
      if lScoped then
      begin
        lMemberName := Name + '.' + s;
        if _EnumMember(Self, p2, s) <> nil then
        begin
          if ( FParser = Self.FParser ) AND NOT Silent then
          MakeError('', ecDuplicateIdentifier, s);
          Result := nil;
          Exit;
        end;
      end else
      begin
        lMemberName := s;
        if IsDuplicate(FastUppercase(s), [dcTypes]) or
          ((FParser = Self.FParser) and
           {$IFDEF PS_USESSUPPORT}_DeclaredInModule(Self, FastUppercase(s), fModule)
           {$ELSE}IsDuplicate(FastUppercase(s), [dcVars, dcProcs, dcConsts]){$ENDIF}) then
        begin
          if ( FParser = Self.FParser ) AND NOT Silent then
          MakeError('', ecDuplicateIdentifier, s);
          Result := nil;
          Exit;
        end;
      end;
      lPos := FParser.CurrTokenPos;
      lRow := FParser.Row;
      lCol := FParser.Col;
      FParser.Next;
      if FParser.CurrTokenId = CSTI_Equal then
      begin
        FParser.Next;
        FInEnumValue := True;
        try
          tempf := ReadConstant(FParser, CSTI_Comma);
        finally
          FInEnumValue := False;
        end;
        if tempf = nil then
        begin
          Result := nil;
          exit;
        end;
        if not _StaticArrayBound(tempf, lValue) then
        begin
          DisposeVariant(tempf);
          if ( FParser = Self.FParser ) AND NOT Silent then
            MakeError('', ecTypeMismatch, '');
          Result := nil;
          exit;
        end;
        DisposeVariant(tempf);
        lNext := lValue;
      end else if lNext > High(Longint) then
      begin
        if ( FParser = Self.FParser ) AND NOT Silent then
          MakeError('', ecTypeMismatch, '');
        Result := nil;
        exit;
      end;
      with AddConstant(lMemberName, p2) do
      begin
        FValue.ts32 := Longint(lNext);
        {$IFDEF PS_USESSUPPORT}
        DeclareUnit:=fModule;
        {$ENDIF}
        DeclarePos:=lPos;
        DeclareRow:=lRow;
        DeclareCol:=lCol;
      end;
      if lNext < lLow then
        lLow := lNext;
      if lNext > lHigh then
        lHigh := lNext;
      Inc(lNext);
      if FParser.CurrTokenId = CSTI_CloseRound then
        Break
      else if FParser.CurrTokenId <> CSTI_Comma then
      begin
        if ( FParser = Self.FParser ) AND NOT Silent then
        MakeError('', ecCloseRoundExpected, '');
        Result := nil;
        Exit;
      end;
      FParser.Next;
    until False;
    FParser.Next;
    TPSEnumType(p2).LowValue := lLow;
    TPSEnumType(p2).HighValue := Cardinal(lHigh);
    Result := p2;
    exit;
  end else
  if FParser.CurrTokenId = CSTII_Array then
  begin
    FParser.Next;
    if FParser.CurrTokenID = CSTI_OpenBlock then
    begin
      FParser.Next;

      // Skip making error while reading type, since we can read here a constant value
      // Try to read next Identifier as a type
      // Parse `array[TKMWareType] of ...`
      VarType := ReadType('', FParser, True{Silent});
      if (VarType = nil) or not SetArrayAsEnumType then
      begin
        // Parse `array[const..const] of ...`
        tempf := ReadConstant(FParser, CSTI_TwoDots);
        if tempf = nil then
        begin
          Result := nil;
          exit;
        end;
        { the run time keeps the bounds as Longints: a bound outside that range is
          refused, as one of no integer type is }
        if not _StaticArrayBound(tempf, FArrayStart) then
        begin
          DisposeVariant(tempf);
          if NOT Silent then
            MakeError('', ecTypeMismatch, '');
          Result := nil;
          exit;
        end;
        DisposeVariant(tempf);
        if FParser.CurrTokenID <> CSTI_TwoDots then
        begin
          if NOT Silent then
            MakeError('', ecPeriodExpected, '');
          Result := nil;
          exit;
        end;
        FParser.Next;
        tempf := ReadConstant(FParser, CSTI_CloseBlock);
        if tempf = nil then
        begin
          Result := nil;
          exit;
        end;
        if not _StaticArrayBound(tempf, FArrayLength) then
        begin
          DisposeVariant(tempf);
          if NOT Silent then
            MakeError('', ecTypeMismatch, '');
          Result := nil;
          exit;
        end;
        DisposeVariant(tempf);
        { the length in 64 bits: the bounds' difference can pass a Longint's range }
        lLength := Int64(FArrayLength) - FArrayStart + 1;
      end
      else
        lLength := FArrayLength;
      if (lLength < 0) or (lLength > MaxInt div 4) then
      begin
        if NOT Silent then
          MakeError('', ecTypeMismatch, '');
        Result := nil;
        exit;
      end;
      FArrayLength := lLength;
      if FParser.CurrTokenID <> CSTI_CloseBlock then
      begin
        if NOT Silent then
          MakeError('', ecCloseBlockExpected, '');
        Result := nil;
        exit;
      end;
      FParser.Next;
    end else
    begin
      FArrayStart := 0;
      FArrayLength := -1;
    end;
    if FParser.CurrTokenId <> CSTII_Of then
    begin
      if ( FParser = Self.FParser ) AND NOT Silent then
      MakeError('', ecOfExpected, '');
      Result := nil;
      exit;
    end;
    FParser.Next;
    TypeNo := ReadType('', FParser);
    if TypeNo = nil then
    begin
      Result := nil;
      exit;
    end;
    if (Name = '') and (FArrayLength = -1) then
    begin
      if TypeNo.Used then
      begin
        for h := 0 to FTypes.Count -1 do
        begin
          p := FTypes[H];
          if (p.BaseType = btArray) and (TPSArrayType(p).ArrayTypeNo = TypeNo) and (Copy(p.Name, 1, 1) <> '!') then
          begin
            Result := p;
            exit;
          end;
        end;
      end;
    end;
    if FArrayLength <> -1 then
    begin
      p := TPSStaticArrayType.Create;
      TPSStaticArrayType(p).StartOffset := FArrayStart;
      TPSStaticArrayType(p).Length := FArrayLength;
      p.BaseType := btStaticArray;
    end else
    begin
      p := TPSArrayType.Create;
      p.BaseType := btArray;
    end;
    if Name <> '' then
    begin
      p.OriginalName := Name;
      p.Name := FastUppercase(Name);
    end
    else
    begin
      if TypeNo.OriginalName = '' then
        p.OriginalName := 'array of ' + TypeNo.Name
      else
        p.OriginalName := 'array of ' + TypeNo.OriginalName;
      p.Name := FastUppercase(p.OriginalName);
    end;
    {$IFDEF PS_USESSUPPORT}
    p.DeclareUnit:=fModule;
    {$ENDIF}
    p.DeclarePos := FParser.CurrTokenPos;
    p.DeclareRow := FParser.Row;
    p.DeclareCol := FParser.Col;
    TPSArrayType(p).ArrayTypeNo := TypeNo;
    if Assigned(FOnAddType) then
      FOnAddType(Self, p);
    FTypes.Add(p);
    Result := p;
    Exit;
  end
  else if FParser.CurrTokenId = CSTII_Record then
  begin
    FParser.Next;
    RecSubVals := TPSList.Create;
    lDesc := nil;
    lVariant := False;
    if not ReadFieldList(False) then
    begin
      ClearRecSubVals(RecSubVals);
      Result := nil;
      exit;
    end;
    FParser.Next; // skip CSTII_End
    P := TPSRecordType.Create;
    TPSRecordType(p).IsPacked := lPacked;
    if lVariant then
      TPSRecordType(p).Variants := lDesc;
    p.Name := FastUppercase(Name);
    p.OriginalName := Name;
    p.BaseType := btRecord;
    {$IFDEF PS_USESSUPPORT}
    p.DeclareUnit:=fModule;
    {$ENDIF}
    p.DeclarePos := FParser.CurrTokenPos;
    p.DeclareRow := FParser.Row;
    p.DeclareCol := FParser.Col;
    for l := 0 to RecSubVals.Count -1 do
    begin
      rvv := RecSubVals[l];
      with TPSRecordType(p).AddRecVal do
      begin
        FieldOrgName := rvv.FieldOrgName;
        FType := rvv.FType;
      end;
      rvv.Free;
    end;
    RecSubVals.Free;
    if Assigned(FOnAddType) then
      FOnAddType(Self, p);
    FTypes.Add(p);
    Result := p;
    Exit;
{$IFNDEF PS_NOINTERFACES}
  end else if FParser.CurrTokenId = CSTII_Interface then
  begin
    FParser.Next;
    if FParser.CurrTokenId <> CSTI_OpenRound then
    begin
      if NOT Silent then
        MakeError('', ecOpenRoundExpected, '');
      Result := nil;
      Exit;
    end;
    FParser.Next;
    if FParser.CurrTokenID <> CSTI_Identifier then
    begin
      if NOT Silent then
        MakeError('', ecIdentifierExpected, '');
      Result := nil;
      exit;
    end;
    InheritedFrom := FParser.GetToken;
    TypeNo := FindType(InheritedFrom);
    if TypeNo = nil then
    begin
      if NOT Silent then
        MakeError('', ecUnknownType, FParser.GetToken);
      Result := nil;
      exit;
    end;
    if TypeNo.BaseType <> btInterface then
    begin
      if NOT Silent then
        MakeError('', ecTypeMismatch, '');
      Result := nil;
      Exit;
    end;
    FParser.Next;
    if FParser.CurrTokenId <> CSTI_CloseRound then
    begin
      if NOT Silent then
        MakeError('', ecCloseRoundExpected, '');
      Result := nil;
      Exit;
    end;
{$IFNDEF PS_NOINTERFACEGUIDBRACKETS}
    FParser.Next;
    if FParser.CurrTokenId <> CSTI_OpenBlock then
    begin
      if NOT Silent then
        MakeError('', ecOpenBlockExpected, '');
      Result := nil;
      Exit;
    end;
{$ENDIF}
    FParser.Next;
    if FParser.CurrTokenId <> CSTI_String then
    begin
      if NOT Silent then
        MakeError('', ecStringExpected, '');
      Result := nil;
      Exit;
    end;
    s := FParser.GetToken;
    lGuidRefused := False;
    try
      Guid := StringToGuid(String(Copy(s, 2, Length(s)-2)));
    except
      on e: Exception do
      begin
        if NOT Silent then
          MakeError('', ecCustomError, tbtstring(e.Message));
        lGuidRefused := True;
      end;
    end;
    { left after the handler: Delphi XE3 to XE5 for Win64 keep the exception object of a handler left by a jump }
    if lGuidRefused then
    begin
      Result := nil;
      Exit;
    end;
{$IFNDEF PS_NOINTERFACEGUIDBRACKETS}
    FParser.Next;
    if FParser.CurrTokenId <> CSTI_CloseBlock then
    begin
      if NOT Silent then
        MakeError('', ecCloseBlockExpected, '');
      Result := nil;
      Exit;
    end;
{$ENDIF}
    Intf := AddInterface(FindInterface(InheritedFrom), Guid, Name);
    FParser.Next;
    repeat
      if not Intf.RegisterMethodEx('', cdStdCall, FParser) then begin
        if NOT Silent then
          MakeError('', ecCustomError, 'Invalid method');
        Result := nil;
        Exit;
      end;
      if FParser.CurrTokenId <> CSTI_Semicolon then begin
        if NOT Silent then
          MakeError('', ecSemicolonExpected, '');
        Result := nil;
        Exit;
      end;
      FParser.Next;
      if (FParser.CurrTokenID = CSTI_Identifier) and (FParser.GetToken = 'SAFECALL') then begin
        TPSInterfaceMethod(Intf.FItems[Intf.FItems.Count-1]).FCC := cdSafeCall;
        FParser.Next;
        if FParser.CurrTokenID <> CSTI_SemiColon then begin
          if NOT Silent then
            MakeError('', ecSemicolonExpected, '');
          Result := nil;
          Exit;
        end;
        FParser.Next;
      end;
    until FParser.CurrTokenId = CSTII_End;
    FParser.Next; // skip CSTII_End
    Result := Intf.FType;
    Exit;
{$ENDIF}
  end else if FParser.CurrTokenId = CSTI_Identifier then
  begin
    s := FParser.GetToken;
    h := MakeHash(s);
    Typeno := nil;
    for l := 0 to FTypes.Count - 1 do
    begin
      p2 := FTypes[l];
      if (p2.NameHash = h) and (p2.Name = s) then
      begin
        FParser.Next;
        Typeno := GetTypeCopyLink(p2);
        Break;
      end;
    end;
    if Typeno = nil then
    begin
      Result := nil;
      if ( FParser = Self.FParser ) AND NOT Silent then
      MakeError('', ecUnknownType, FParser.OriginalToken);
      exit;
    end;
    if Name <> '' then
    begin
      p := TPSTypeLink.Create;
      p.Name := FastUppercase(Name);
      p.OriginalName := Name;
      p.BaseType := BtTypeCopy;
      {$IFDEF PS_USESSUPPORT}
      p.DeclareUnit:=fModule;
      {$ENDIF}
      p.DeclarePos := FParser.CurrTokenPos;
      p.DeclareRow := FParser.Row;
      p.DeclareCol := FParser.Col;
      TPSTypeLink(p).LinkTypeNo := TypeNo;
      if Assigned(FOnAddType) then
        FOnAddType(Self, p);
      FTypes.Add(p);
      Result := p;
      Exit;
    end else
    begin
      Result := TypeNo;
      exit;
    end;
  end;
  Result := nil;
  if ( FParser = Self.FParser ) AND NOT Silent then
  MakeError('', ecIdentifierExpected, '');
  Exit;
end;

function TPSPascalCompiler.VarIsDuplicate(Proc: TPSInternalProcedure; const Varnames, s: tbtString): Boolean;
var
  h, l: Longint;
  x: TPSProcedure;
  v: tbtString;
begin
  h := MakeHash(s);
  if (s = 'RESULT') and (Proc <> nil) and (Proc.Decl.Result <> nil) then
  begin
    Result := True;
    exit;
  end;

  for l := FProcs.Count - 1 downto 0 do
  begin
    x := FProcs.Data[l];
    if x.ClassType = TPSInternalProcedure then
    begin
      if (h = TPSInternalProcedure(x).NameHash) and (s = TPSInternalProcedure(x).Name) then
      begin
        Result := True;
        exit;
      end;
    end
    else
    begin
      if (TPSExternalProcedure(x).RegProc.NameHash = h) and (TPSExternalProcedure(x).RegProc.Name = s) then
      begin
        Result := True;
        exit;
      end;
    end;
  end;
  if proc <> nil then
  begin
    for l := proc.ProcVars.Count - 1 downto 0 do
    begin
      if (PIFPSProcVar(proc.ProcVars.Data[l]).NameHash = h) and
        (PIFPSProcVar(proc.ProcVars.Data[l]).Name = s) then
      begin
        Result := True;
        exit;
      end;
    end;
    for l := Proc.FDecl.ParamCount -1 downto 0 do
    begin
      if (Proc.FDecl.Params[l].Name = s) then
      begin
        Result := True;
        exit;
      end;
    end;
    for l := Proc.FLabels.Count -1 downto 0 do
    begin
      v := Proc.FLabels[l];
      delete(v, 1, 4);
      if Longint((@v[1])^) = h then
      begin
        delete(v, 1, 4);
        if v = s then
        begin
          Result := True;
          exit;
        end;
      end;
    end;
  end
  else
  begin
    for l := FVars.Count - 1 downto 0 do
    begin
      if (TPSVar(FVars.Data[l]).NameHash = h) and
        (TPSVar(FVars.Data[l]).Name = s) then
      begin
        Result := True;
        exit;
      end;
    end;
  end;
  v := VarNames;
  while Pos(tbtchar('|'), v) > 0 do
  begin
    if FastUppercase(copy(v, 1, Pos(tbtchar('|'), v) - 1)) = s then
    begin
      Result := True;
      exit;
    end;
    Delete(v, 1, Pos(tbtchar('|'), v));
  end;
  for l := FConstants.Count -1 downto 0 do
  begin
    if (TPSConstant(FConstants.Data[l]).NameHash = h) and
      (TPSConstant(FConstants.Data[l]).Name = s) then
    begin
      Result := True;
      exit;
    end;
  end;
  Result := False;
end;


function TPSPascalCompiler.DoVarBlock(proc: TPSInternalProcedure): Boolean;
var
  VarName, s: tbtString;
  VarType: TPSType;
  VarNo: Cardinal;
  v: TPSVar;
  vp: PIFPSProcVar;
  EPos, ERow, ECol: Integer;
  lOldProc: TPSInternalProcedure;
begin
  Result := False;
  FParser.Next; // skip CSTII_Var
  if FParser.CurrTokenId <> CSTI_Identifier then
  begin
    MakeError('', ecIdentifierExpected, '');
    exit;
  end;
  repeat
    VarNAme := '';
    if VarIsDuplicate(proc, VarName, FParser.GetToken) then
    begin
      MakeError('', ecDuplicateIdentifier, FParser.OriginalToken);
      exit;
    end;
    VarName := FParser.OriginalToken + '|';
    Varno := 0;
    if @FOnUseVariable <> nil then
    begin
      if Proc <> nil then
        FOnUseVariable(Self, ivtVariable, Proc.ProcVars.Count + VarNo, FProcs.Count -1, FParser.CurrTokenPos, '')
      else
        FOnUseVariable(Self, ivtGlobal, FVars.Count + VarNo, InvalidVal, FParser.CurrTokenPos, '')
    end;
    EPos:=FParser.CurrTokenPos;
    ERow:=FParser.Row;
    ECol:=FParser.Col;
    FParser.Next;
    while FParser.CurrTokenId = CSTI_Comma do
    begin
      FParser.Next;
      if FParser.CurrTokenId <> CSTI_Identifier then
      begin
        MakeError('', ecIdentifierExpected, '');
        Exit;
      end;
      if VarIsDuplicate(proc, VarName, FParser.GetToken) then
      begin
        MakeError('', ecDuplicateIdentifier, FParser.OriginalToken);
        exit;
      end;
      VarName := VarName + FParser.OriginalToken + '|';
      Inc(varno);
      if @FOnUseVariable <> nil then
      begin
        if Proc <> nil then
          FOnUseVariable(Self, ivtVariable, Proc.ProcVars.Count + VarNo, FProcs.Count -1, FParser.CurrTokenPos, '')
        else
          FOnUseVariable(Self, ivtGlobal, FVars.Count + VarNo, InvalidVal, FParser.CurrTokenPos, '')
      end;
      FParser.Next;
    end;
    if FParser.CurrTokenId <> CSTI_Colon then
    begin
      MakeError('', ecColonExpected, '');
      exit;
    end;
    FParser.Next;
    lOldProc := FDeclaringProc;
    FDeclaringProc := proc;
    try
      VarType := at2ut(ReadType('', FParser));
    finally
      FDeclaringProc := lOldProc;
    end;
    if VarType = nil then
    begin
      exit;
    end;
    while Pos(tbtchar('|'), VarName) > 0 do
    begin
      s := copy(VarName, 1, Pos(tbtchar('|'), VarName) - 1);
      Delete(VarName, 1, Pos(tbtchar('|'), VarName));
      if proc = nil then
      begin
        v := TPSVar.Create;
        v.OrgName := s;
        v.Name := FastUppercase(s);
        {$IFDEF PS_USESSUPPORT}
        v.DeclareUnit:=fModule;
        {$ENDIF}
        v.DeclarePos := EPos;
        v.DeclareRow := ERow;
        v.DeclareCol := ECol;
        v.FType := VarType;
        if Assigned(FOnAddGlobalVar) then
        try
          FOnAddGlobalVar(Self, v);
        except
          v.Free;
          raise;
        end;
        FVars.Add(v);
      end
      else
      begin
        vp := TPSProcVar.Create;
        vp.OrgName := s;
        vp.Name := FastUppercase(s);
        vp.aType := VarType;
        {$IFDEF PS_USESSUPPORT}
        vp.DeclareUnit:=fModule;
        {$ENDIF}
        vp.DeclarePos := EPos;
        vp.DeclareRow := ERow;
        vp.DeclareCol := ECol;
        proc.ProcVars.Add(vp);
      end;
    end;
    if FParser.CurrTokenId <> CSTI_Semicolon then
    begin
      MakeError('', ecSemicolonExpected, '');
      exit;
    end;
    FParser.Next;
  until FParser.CurrTokenId <> CSTI_Identifier;
  Result := True;
end;

function TPSPascalCompiler.NewProc(const OriginalName, Name: tbtString): TPSInternalProcedure;
begin
  Result := TPSInternalProcedure.Create;
  Result.OriginalName := OriginalName;
  Result.Name := Name;
  {$IFDEF PS_USESSUPPORT}
  Result.DeclareUnit:=fModule;
  {$ENDIF}
  Result.DeclarePos := FParser.CurrTokenPos;
  Result.DeclareRow := FParser.Row;
  Result.DeclareCol := FParser.Col;
  FProcs.Add(Result);
end;

function TPSPascalCompiler.IsProcDuplicLabel(Proc: TPSInternalProcedure; const s: tbtString): Boolean;
var
  i: Longint;
  h: Longint;
  u: tbtString;
begin
  h := MakeHash(s);
  if s = 'RESULT' then
    Result := True
  else if Proc.Name = s then
    Result := True
  else if IsDuplicate(s, [dcVars, dcConsts, dcProcs]) then
    Result := True
  else
  begin
    for i := 0 to Proc.Decl.ParamCount -1 do
    begin
      if Proc.Decl.Params[i].Name = s then
      begin
        Result := True;
        exit;
      end;
    end;
    for i := 0 to Proc.ProcVars.Count -1 do
    begin
      if (PIFPSProcVar(Proc.ProcVars[I]).NameHash = h) and (PIFPSProcVar(Proc.ProcVars[I]).Name = s) then
      begin
        Result := True;
        exit;
      end;
    end;
    for i := 0 to Proc.FLabels.Count -1 do
    begin
      u := Proc.FLabels[I];
      delete(u, 1, 4);
      if Longint((@u[1])^) = h then
      begin
        delete(u, 1, 4);
        if u = s then
        begin
          Result := True;
          exit;
        end;
      end;
    end;
    Result := False;
  end;
end;


function TPSPascalCompiler.ProcessLabel(Proc: TPSInternalProcedure): Boolean;
var
  CurrLabel: tbtString;
{$IFDEF FPC}
  lEntry: tbtString;
{$ENDIF}
begin
  FParser.Next;
  while true do
  begin
    if FParser.CurrTokenId <> CSTI_Identifier then
    begin
      MakeError('', ecIdentifierExpected, '');
      Result := False;
      exit;
    end;
    CurrLabel := FParser.GetToken;
    if IsProcDuplicLabel(Proc, CurrLabel) then
    begin
      MakeError('', ecDuplicateIdentifier, CurrLabel);
      Result := False;
      exit;
    end;
    FParser.Next;
    {$IFDEF FPC}
    { a label's record is binary: a position of all ones, the name's hash, the name }
    lEntry := '';
    _PSAppendBytes(lEntry, PS_mi2s($FFFFFFFF));
    _PSAppendBytes(lEntry, PS_mi2s(MakeHash(CurrLabel)));
    _PSAppendBytes(lEntry, CurrLabel);
    Proc.FLabels.Add(lEntry);
    {$ELSE}
    Proc.FLabels.Add(PS_mi2s($FFFFFFFF)+PS_mi2s(MakeHash(CurrLabel))+CurrLabel);
    {$ENDIF}
    if FParser.CurrTokenId = CSTI_Semicolon then
    begin
      FParser.Next;
      Break;
    end;
    if FParser.CurrTokenId <> CSTI_Comma then
    begin
      MakeError('', ecCommaExpected, '');
      Result := False;
      exit;
    end;
    FParser.Next;
  end;
  Result := True;
end;

procedure TPSPascalCompiler.Debug_SavePosition(ProcNo: Cardinal; Proc: TPSInternalProcedure);
var
  Row,
  Col,
  Pos: Cardinal;
  s: tbtString;
begin
  Row := FParser.Row;
  Col := FParser.Col;
  Pos := FParser.CurrTokenPos;
  {$IFNDEF PS_USESSUPPORT}
  s := '';
  {$ELSE}
  s := fModule;
  {$ENDIF}
  if @FOnTranslateLineInfo <> nil then
    FOnTranslateLineInfo(Self, Pos, Row, Col, S);
  {$IFDEF FPC}
  WriteDebugData(#4 + s + #1);
  WriteDebugData(Ps_mi2s(ProcNo));
  WriteDebugData(Ps_mi2s(Length(Proc.Data)));
  WriteDebugData(Ps_mi2s(Pos));
  WriteDebugData(Ps_mi2s(Row));
  WriteDebugData(Ps_mi2s(Col));
  {$ELSE}
  WriteDebugData(#4 + s + #1 + PS_mi2s(ProcNo) + PS_mi2s(Length(Proc.Data)) + PS_mi2s(Pos) + PS_mi2s(Row)+ PS_mi2s(Col));
  {$ENDIF}
end;

procedure TPSPascalCompiler.Debug_WriteParams(ProcNo: Cardinal; Proc: TPSInternalProcedure);
var
  I: Longint;
  s: tbtString;
begin
  {$IFDEF FPC}
  s := #2;
  _PSAppendBytes(s, PS_mi2s(ProcNo));
  {$ELSE}
  s := #2 + PS_mi2s(ProcNo);
  {$ENDIF}
  if Proc.Decl.Result <> nil then
  begin
    {$IFDEF FPC}
    _PSAppendBytes(s, 'Result');
    _PSAppendByte(s, 1);
    {$ELSE}
    s := s + 'Result' + #1;
    {$ENDIF}
  end;
  for i := 0 to Proc.Decl.ParamCount -1 do
    {$IFDEF FPC}
    begin
      _PSAppendBytes(s, Proc.Decl.Params[i].OrgName);
      _PSAppendByte(s, 1);
    end;
    {$ELSE}
    s := s + Proc.Decl.Params[i].OrgName + #1;
    {$ENDIF}
  {$IFDEF FPC}
  _PSAppendByte(s, 0);
  _PSAppendByte(s, 3);
  _PSAppendBytes(s, PS_mi2s(ProcNo));
  {$ELSE}
  s := s + #0#3 + PS_mi2s(ProcNo);
  {$ENDIF}
  for I := 0 to Proc.ProcVars.Count - 1 do
  begin
    {$IFDEF FPC}
    _PSAppendBytes(s, PIFPSProcVar(Proc.ProcVars[I]).OrgName);
    _PSAppendByte(s, 1);
    {$ELSE}
    s := s + PIFPSProcVar(Proc.ProcVars[I]).OrgName + #1;
    {$ENDIF}
  end;
  {$IFDEF FPC}
  _PSAppendByte(s, 0);
  {$ELSE}
  s := s + #0;
  {$ENDIF}
  WriteDebugData(s);
end;

procedure TPSPascalCompiler.CheckForUnusedVars(Func: TPSInternalProcedure);
var
  i: Integer;
  p: PIFPSProcVar;
begin
  for i := 0 to Func.ProcVars.Count -1 do
  begin
    p := Func.ProcVars[I];
    if not p.Used then
    begin
      with MakeHint({$IFDEF PS_USESSUPPORT}p.DeclareUnit{$ELSE}''{$ENDIF}, ehVariableNotUsed, p.Name) do
      begin
        FRow := p.DeclareRow;
        FCol := p.DeclareCol;
        FPosition := p.DeclarePos;
      end;
    end;
  end;
  if (not Func.ResultUsed) and (Func.Decl.Result <> nil) then
  begin
      with MakeHint({$IFDEF PS_USESSUPPORT}Func.DeclareUnit{$ELSE}''{$ENDIF}, ehVariableNotUsed, 'Result') do
      begin
        FRow := Func.DeclareRow;
        FCol := Func.DeclareCol;
        FPosition := Func.DeclarePos;
      end;
  end;
end;

function TPSPascalCompiler.ProcIsDuplic(Decl: TPSParametersDecl; const FunctionName, FunctionParamNames: tbtString; const s: tbtString; Func: TPSInternalProcedure; IsFunc: Boolean): Boolean;
var
  i: Longint;
  u: tbtString;
begin
  if (s = 'RESULT') and IsFunc then
    Result := True
  else if FunctionName = s then
    Result := True
  else
  begin
    for i := 0 to Decl.ParamCount -1 do
    begin
      if Decl.Params[i].Name = s then
      begin
        Result := True;
        exit;
      end;
    end;
    if _NameInList(s, FunctionParamNames) then
    begin
      Result := True;
      exit;
    end;
    if Func = nil then
    begin
      result := False;
      exit;
    end;
    for i := 0 to Func.ProcVars.Count -1 do
    begin
      if s = PIFPSProcVar(Func.ProcVars[I]).Name then
      begin
        Result := True;
        exit;
      end;
    end;
    for i := 0 to Func.FLabels.Count -1 do
    begin
      u := Func.FLabels[I];
      delete(u, 1, 8);
      if u = s then
      begin
        Result := True;
        exit;
      end;
    end;
    Result := False;
  end;
end;
procedure WriteProcVars(Func:TPSInternalProcedure; t: TPSList);
var
  l: Longint;
  v: PIFPSProcVar;
begin
  for l := 0 to t.Count - 1 do
  begin
    v := t[l];
    Func.Data := Func.Data  + TbtAnsiChar(cm_pt) + PS_mi2d(v.AType.FinalTypeNo);
  end;
end;


function TPSPascalCompiler.ApplyAttribsToFunction(func: TPSProcedure): boolean;
var
  i: Longint;
begin
  for i := 0 to Func.Attributes.Count -1 do
  begin
    if @Func.Attributes.Items[i].AType.OnApplyAttributeToProc <> nil then
    begin
      if not Func.Attributes.Items[i].AType.OnApplyAttributeToProc(Self, Func, Func.Attributes.Items[i]) then
      begin
        Result := false;
        exit;
      end;
    end;
  end;
  result := true;
end;


{ Whether aDecl names its parameters as aOther does, in any case; both have
  the same number of parameters }
function _SameParamNames(aDecl, aOther: TPSParametersDecl): Boolean;
var
  lIdx : Longint;
begin
  Result := False;
  for lIdx := 0 to Pred(aDecl.ParamCount) do
    if aDecl.Params[lIdx].Name <> aOther.Params[lIdx].Name then
      Exit;
  Result := True;
end;

function TPSPascalCompiler.ProcessFunction(AlwaysForward: Boolean; Att: TPSAttributes): Boolean;
var
  FunctionType: TFuncType;
  OriginalName, FunctionName: tbtString;
  FunctionParamNames: tbtString;
  FunctionTempType: TPSType;
  ParamNo: Cardinal;
  FunctionDecl: TPSParametersDecl;
  modifier: TPSParameterMode;
  lConst: Boolean;
  Func: TPSInternalProcedure;
  F2: TPSProcedure;
  EPos, ECol, ERow: Cardinal;
  E2Pos, E2Col, E2Row: Cardinal;
  pp: TPSRegProc;
  pp2: TPSExternalProcedure;
  FuncNo, I: Longint;
  Block: TPSBlockInfo;
  lMessages, lMsgIdx: Cardinal;
  lFirstParam: Longint;
  lOverloadable: Boolean;

  { every routine of the name is the script's own and declared overload, and
    no type, variable, constant or host routine has the name }
  function ScriptOverloadsOnly(const aName: tbtString): Boolean;
  var
    l: Longint;
    x: TPSProcedure;
  begin
    Result := False;
    if IsDuplicate(aName, [dcTypes, dcVars, dcConsts]) then
      exit;
    for l := 0 to FRegProcs.Count - 1 do
      if TPSRegProc(FRegProcs[l]).Name = aName then
        exit;
    for l := 0 to FProcs.Count - 1 do
    begin
      x := FProcs[l];
      if x.ClassType <> TPSInternalProcedure then
      begin
        if TPSExternalProcedure(x).RegProc.Name = aName then
        begin
          Result := False;
          exit;
        end;
      end else if TPSInternalProcedure(x).Name = aName then
      begin
        if not TPSInternalProcedure(x).Decl.Overload then
        begin
          Result := False;
          exit;
        end;
        Result := True;
      end;
    end;
  end;

  { the parameters' types alike, whatever their modes and the results: two
    overloads that tell apart by these alone are one, as in Delphi }
  function SameTypes(a, b: TPSParametersDecl): Boolean;
  var
    l: Longint;
  begin
    Result := a.ParamCount = b.ParamCount;
    l := 0;
    while Result and (l < a.ParamCount) do
    begin
      Result := (a.Params[l].aType = b.Params[l].aType) or ((a.Params[l].aType <> nil) and (b.Params[l].aType <> nil) and
        (GetTypeCopyLink(a.Params[l].aType) = GetTypeCopyLink(b.Params[l].aType)));
      Inc(l);
    end;
  end;

  procedure Duplicate;
  begin
    with MakeError('', ecDuplicateIdentifier, FunctionName) do
      SetCustomPos(EPos, ERow, ECol);
  end;

begin
  Result := False;
  lOverloadable := False;

  if att = nil then
  begin
    Att := TPSAttributes.Create;
    if not ReadAttributes(Att) then
    begin
      att.free;
      exit;
    end;
  end;

  if FParser.CurrTokenId = CSTII_Procedure then
    FunctionType := ftProc
  else
    FunctionType := ftFunc;
  Func := nil;
  EPos := FParser.CurrTokenPos;
  ERow := FParser.Row;
  ECol := FParser.Col;
  FParser.Next;
  if FParser.CurrTokenId <> CSTI_Identifier then
  begin
    MakeError('', ecIdentifierExpected, '');
    att.free;
    exit;
  end;
  if assigned(FOnFunctionStart) then
    FOnFunctionStart({$IFDEF PS_USESSUPPORT}fModule + '.' + {$ENDIF}FParser.OriginalToken, EPos, ERow, ECol);
  EPos := FParser.CurrTokenPos;
  ERow := FParser.Row;
  ECol := FParser.Col;
  OriginalName := FParser.OriginalToken;
  FunctionName := FParser.GetToken;
  FuncNo := -1;
  for i := 0 to FProcs.Count -1 do
  begin
    f2 := FProcs[I];
    if (f2.ClassType = TPSInternalProcedure) and (TPSInternalProcedure(f2).Name = FunctionName) and (TPSInternalProcedure(f2).Forwarded) then
    begin
      Func := FProcs[I];
      FuncNo := i;
      Break;
    end;
  end;
  if (Func = nil) and IsDuplicate(FunctionName, [dcTypes, dcProcs, dcVars, dcConsts]) then
  begin
    { the name of the script's overloads: this may be another, its directives tell }
    lOverloadable := ScriptOverloadsOnly(FunctionName);
    if not lOverloadable then
    begin
      att.free;
      MakeError('', ecDuplicateIdentifier, FunctionName);
      exit;
    end;
  end;
  FParser.Next;
  FunctionDecl := TPSParametersDecl.Create;
  try
    if FParser.CurrTokenId = CSTI_OpenRound then
    begin
      FParser.Next;
      if FParser.CurrTokenId = CSTI_CloseRound then
      begin
        FParser.Next;
      end
      else
      begin
        if FunctionType = ftFunc then
          ParamNo := 1
        else
          ParamNo := 0;
        while True do
        begin
          lConst := False;
          if FParser.CurrTokenId = CSTII_Const then
          begin
            modifier := pmIn;
            lConst := True;
            FParser.Next;
          end
          else
          if FParser.CurrTokenId = CSTII_Out then
          begin
            modifier := pmOut;
            FParser.Next;
          end
          else
          if FParser.CurrTokenId = CSTII_Var then
          begin
            modifier := pmInOut;
            FParser.Next;
          end
          else
            modifier := pmIn;
          if FParser.CurrTokenId <> CSTI_Identifier then
          begin
            MakeError('', ecIdentifierExpected, '');
            exit;
          end;
          E2Pos := FParser.CurrTokenPos;
          E2Row := FParser.Row;
          E2Col := FParser.Col;
          FunctionParamNames := '';
          if ProcIsDuplic(FunctionDecl, FunctionName, FunctionParamNames, FParser.GetToken, Func, FunctionType = ftFunc) then
          begin
            MakeError('', ecDuplicateIdentifier, FParser.OriginalToken);
            exit;
          end;
          FunctionParamNames := FParser.OriginalToken + '|';
          if @FOnUseVariable <> nil then
            FOnUseVariable(Self, ivtParam, ParamNo, FProcs.Count, FParser.CurrTokenPos, '');
          inc(ParamNo);
          FParser.Next;
          while FParser.CurrTokenId = CSTI_Comma do
          begin
            FParser.Next;
            if FParser.CurrTokenId <> CSTI_Identifier then
            begin
              MakeError('', ecIdentifierExpected, '');
              exit;
            end;
          if ProcIsDuplic(FunctionDecl, FunctionName, FunctionParamNames, FParser.GetToken, Func, FunctionType = ftFunc) then
            begin
              MakeError('', ecDuplicateIdentifier, FParser.OriginalToken);
              exit;
            end;
            if @FOnUseVariable <> nil then
              FOnUseVariable(Self, ivtParam, ParamNo, FProcs.Count, FParser.CurrTokenPos, '');
            inc(ParamNo);
            FunctionParamNames := FunctionParamNames + FParser.OriginalToken + '|';
            FParser.Next;
          end;
          if FParser.CurrTokenId <> CSTI_Colon then
          begin
            MakeError('', ecColonExpected, '');
            exit;
          end;
          FParser.Next;
          FunctionTempType := at2ut(ReadType('', FParser));
          if FunctionTempType = nil then
            exit;
          lFirstParam := FunctionDecl.ParamCount;
          while Pos(tbtchar('|'), FunctionParamNames) > 0 do
          begin
            with FunctionDecl.AddParam do
            begin
              OrgName := copy(FunctionParamNames, 1, Pos(tbtchar('|'), FunctionParamNames) - 1);
              Mode := modifier;
              IsConst := lConst;
              aType := FunctionTempType;
              {$IFDEF PS_USESSUPPORT}
              DeclareUnit:=fModule;
              {$ENDIF}
              DeclarePos:=E2Pos;
              DeclareRow:=E2Row;
              DeclareCol:=E2Col;
            end;
            Delete(FunctionParamNames, 1, Pos(tbtchar('|'), FunctionParamNames));
          end;
          if not ReadParamDefault(FParser, FunctionDecl, lFirstParam, True) then
            exit;
          if FParser.CurrTokenId = CSTI_CloseRound then
            break;
          if FParser.CurrTokenId <> CSTI_Semicolon then
          begin
            MakeError('', ecSemicolonExpected, '');
            exit;
          end;
          FParser.Next;
        end;
        FParser.Next;
      end;
    end;
    if FunctionType = ftFunc then
    begin
      if FParser.CurrTokenId <> CSTI_Colon then
      begin
        MakeError('', ecColonExpected, '');
        exit;
      end;
      FParser.Next;
      FunctionTempType := at2ut(ReadType('', FParser));
      if FunctionTempType = nil then
        exit;
      FunctionDecl.Result := FunctionTempType;
    end;
    if FParser.CurrTokenId <> CSTI_Semicolon then
    begin
      MakeError('', ecSemicolonExpected, '');
      exit;
    end;
    FParser.Next;
    if (FParser.CurrTokenId = CSTI_Identifier) and (FParser.GetToken = 'OVERLOAD') then
    begin
      FunctionDecl.Overload := True;
      FParser.Next;
      if FParser.CurrTokenId <> CSTI_Semicolon then
      begin
        MakeError('', ecSemicolonExpected, '');
        exit;
      end;
      FParser.Next;
      if FParser.CurrTokenID = CSTII_External then
      begin
        MakeError('', ecCustomError, 'An external routine cannot be overloaded');
        exit;
      end;
    end;
    if lOverloadable and not FunctionDecl.Overload then
    begin
      Duplicate;
      exit;
    end;
    { a forward declaration of an overloaded name: the one of these
      parameters, or none, and this is another overload }
    if (Func <> nil) and Func.Decl.Overload and
      not (FunctionDecl.Same(Func.Decl) and _SameParamNames(FunctionDecl, Func.Decl)) then
    begin
      Func := nil;
      FuncNo := -1;
      for i := 0 to FProcs.Count - 1 do
      begin
        f2 := FProcs[i];
        if (f2.ClassType = TPSInternalProcedure) and (TPSInternalProcedure(f2).Name = FunctionName) and
          TPSInternalProcedure(f2).Forwarded and FunctionDecl.Same(TPSInternalProcedure(f2).Decl) and
          _SameParamNames(FunctionDecl, TPSInternalProcedure(f2).Decl) then
        begin
          Func := TPSInternalProcedure(f2);
          FuncNo := i;
          Break;
        end;
      end;
      if (Func = nil) and not (FunctionDecl.Overload and ScriptOverloadsOnly(FunctionName)) then
      begin
        Duplicate;
        exit;
      end;
    end;
    { an overload of the parameter types of another one }
    if FunctionDecl.Overload and (Func = nil) then
      for i := 0 to FProcs.Count - 1 do
      begin
        f2 := FProcs[i];
        if (f2.ClassType = TPSInternalProcedure) and (TPSInternalProcedure(f2).Name = FunctionName) and
          SameTypes(FunctionDecl, TPSInternalProcedure(f2).Decl) then
        begin
          Duplicate;
          exit;
        end;
      end;
    if (Func = nil) and (FParser.CurrTokenID = CSTII_External) then
    begin
      FParser.Next;
      if FParser.CurrTokenID <> CSTI_String then
      begin
        MakeError('', ecStringExpected, '');
        exit;
      end;
      FunctionParamNames := FParser.GetToken;
      FunctionParamNames := copy(FunctionParamNames, 2, length(FunctionParamNames) - 2);
      FParser.Next;
      if FParser.CurrTokenID <> CSTI_Semicolon then
      begin
        MakeError('', ecSemicolonExpected, '');
        exit;
      end;
      FParser.Next;
      if @FOnExternalProc = nil then
      begin
        { the host takes no library that declares external routines }
        MakeError('', ecCustomError, 'External routines are not supported');
        exit;
      end;
      lMessages := FMessages.Count;
      pp := FOnExternalProc(Self, FunctionDecl, OriginalName, FunctionParamNames);
      if pp = nil then
      begin
        { a handler refusing the declaration reports why; only where it
          reported no error -- a warning or hint is none -- does the compiler
          add one of its own, which has no text }
        lMsgIdx := lMessages;
        while lMsgIdx < FMessages.Count do
        begin
          if TObject(FMessages[lMsgIdx]) is TPSPascalCompilerError then
            exit;
          Inc(lMsgIdx);
        end;
        MakeError('', ecCustomError, '');
        exit;
      end;
      pp2 := TPSExternalProcedure.Create;
      pp2.Attributes.Assign(att, true);
      pp2.RegProc := pp;
      {$IFDEF PS_USESSUPPORT}
      pp2.DeclareUnit := fModule;
      {$ENDIF}
      FProcs.Add(pp2);
      FRegProcs.Add(pp);
      Result := ApplyAttribsToFunction(pp2);
      Exit;
    end else if (FParser.CurrTokenID = CSTII_Forward) or AlwaysForward then
    begin
      if Func <> nil then
      begin
        MakeError('', ecBeginExpected, '');
        exit;
      end;
      if not AlwaysForward then
      begin
        FParser.Next;
        if FParser.CurrTokenID  <> CSTI_Semicolon then
        begin
          MakeError('', ecSemicolonExpected, '');
          Exit;
        end;
        FParser.Next;
      end;
      Func := NewProc(OriginalName, FunctionName);
      Func.Attributes.Assign(Att, True);
      Func.Forwarded := True;
      {$IFDEF PS_USESSUPPORT}
      Func.FDeclareUnit := fModule;
      {$ENDIF}
      Func.FDeclarePos := EPos;
      Func.FDeclareRow := ERow;
      Func.FDeclareCol := ECol;
      Func.Decl.Assign(FunctionDecl);
      Result := ApplyAttribsToFunction(Func);
      exit;
    end;
    if (Func = nil) then
    begin
      Func := NewProc(OriginalName, FunctionName);
      Func.Attributes.Assign(att, True);
      Func.Decl.Assign(FunctionDecl);
      {$IFDEF PS_USESSUPPORT}
      Func.FDeclareUnit := fModule;
      {$ENDIF}
      Func.FDeclarePos := EPos;
      Func.FDeclareRow := ERow;
      Func.FDeclareCol := ECol;
      FuncNo := FProcs.Count -1;
      if not ApplyAttribsToFunction(Func) then
      begin
        result := false;
        exit;
      end;
    end else begin
      if not FunctionDecl.Same(Func.Decl) or not _SameParamNames(FunctionDecl, Func.Decl) then
      begin
        MakeError('', ecForwardParameterMismatch, '');
        Result := false;
        exit;
      end;
      Func.Forwarded := False;
    end;
    if FParser.CurrTokenID = CSTII_Export then
    begin
      FParser.Next;
      if FParser.CurrTokenID <> CSTI_Semicolon then
      begin
        MakeError('', ecSemicolonExpected, '');
        exit;
      end;
      FParser.Next;
    end;
    while FParser.CurrTokenId <> CSTII_Begin do
    begin
      if FParser.CurrTokenId = CSTII_Var then
      begin
        if not DoVarBlock(Func) then
          exit;
      end else if FParser.CurrTokenId = CSTII_Label then
      begin
        if not ProcessLabel(Func) then
          Exit;
      end else
      begin
        MakeError('', ecBeginExpected, '');
        exit;
      end;
    end;
    Debug_WriteParams(FuncNo, Func);
    WriteProcVars(Func, Func.ProcVars);
    Block := TPSBlockInfo.Create(FGlobalBlock);
    Block.SubType := tProcBegin;
    Block.ProcNo := FuncNo;
    Block.Proc := Func;
    if not ProcessSub(Block) then
    begin
      Block.Free;
      exit;
    end;
    Block.Free;
    CheckForUnusedVars(Func);
    Result := ProcessLabelForwards(Func);
    if assigned(FOnFunctionEnd) then
      OnFunctionEnd({$IFDEF PS_USESSUPPORT}fModule + '.' + {$ENDIF}OriginalName, FParser.CurrTokenPos, FParser.Row, FParser.Col);
  finally
    FunctionDecl.Free;
    att.Free;
  end;
end;

function GetParamType(BlockInfo: TPSBlockInfo; I: Longint): TPSType;
begin
  if BlockInfo.Proc.Decl.Result <> nil then dec(i);
  if i = -1 then
    Result := BlockInfo.Proc.Decl.Result
  else
  begin
    Result := BlockInfo.Proc.Decl.Params[i].aType;
  end;
end;

function TPSPascalCompiler.GetTypeNo(BlockInfo: TPSBlockInfo; p: TPSValue): TPSType;
begin
  if p.ClassType = TPSUnValueOp then
    Result := TPSUnValueOp(p).aType
  else if p.ClassType = TPSBinValueOp then
    Result := TPSBinValueOp(p).aType
  else if p.ClassType = TPSValueArray then
    Result := at2ut(FindType('TVariantArray'))
  else if p.ClassType = TPSValueData then
    Result := TPSValueData(p).Data.FType
  else if p is TPSValueProc then
    Result := TPSValueProc(p).ResultType
  else if (p is TPSValueVar) and (TPSValueVar(p).RecCount > 0) then
    Result := TPSValueVar(p).RecItem[TPSValueVar(p).RecCount - 1].aType
  else if p.ClassType = TPSValueGlobalVar then
    Result := TPSVar(FVars[TPSValueGlobalVar(p).GlobalVarNo]).FType
  else if p.ClassType = TPSValueParamVar then
    Result := GetParamType(BlockInfo, TPSValueParamVar(p).ParamNo)
  else if p is TPSValueLocalVar then
    Result := TPSProcVar(BlockInfo.Proc.ProcVars[TPSValueLocalVar(p).LocalVarNo]).AType
  else if p.classtype = TPSValueReplace then
    Result := GetTypeNo(BlockInfo, TPSValueReplace(p).NewValue)
  else
    Result := nil;
end;

function IsSameScriptType(t1, t2: TPSType): Boolean; forward;

function TPSPascalCompiler.IsScriptPointer(aType: TPSType): Boolean;
begin
  Result := (aType <> nil) and (FPointerType <> nil) and (GetTypeCopyLink(aType) = FPointerType);
end;

function TPSPascalCompiler.IsVarInCompatible(ft1, ft2: TPSType): Boolean;
begin
  ft1 := GetTypeCopyLink(ft1);
  ft2 := GetTypeCopyLink(ft2);
  Result := (ft1 <> ft2) and (ft2 <> nil);
  if Result and IsSameScriptType(ft1, ft2) then
    Result := False;
end;

{ the default value of the parameters aDecl took last, from aFirst on, where
  the token after their type is "=": of one parameter, by value or const, a
  constant of its type, a set constant of its set type ([a, c..d], []) or nil,
  as in Delphi; a parameter after one with a default needs one too. aReport
  False: a host's declaration, refused with no message }
function TPSPascalCompiler.ReadParamDefault(aParser: TPSPascalParser; aDecl: TPSParametersDecl; aFirst: Longint;
  aReport: Boolean): Boolean;

  function Refuse(aError: TPSPascalCompilerErrorType; const aText: tbtString): Boolean;
  begin
    if aReport then
      MakeError('', aError, aText);
    Result := False;
  end;

  { [a, b, c..d]: each member a constant of the set's base type; nil where one
    is not, the parser behind the bracket otherwise }
  function ReadSetDefault(aSet: TPSSetType): PIfRVariant;

    function Member(aValue: PIfRVariant; var aOrd: Longint): Boolean;
    var
      lBase: TPSType;
    begin
      lBase := GetTypeCopyLink(aSet.SetType);
      Result := (aValue <> nil) and ((GetTypeCopyLink(aValue.FType) = lBase) or
        (IsIntType(aValue.FType.BaseType) and IsIntType(lBase.BaseType)) or
        (IsCharType(aValue.FType.BaseType) and IsCharType(lBase.BaseType)));
      if Result then
      begin
        aOrd := GetInt(aValue, Result);
        Result := Result and (aOrd >= 0) and (aOrd < aSet.BitSize);
      end;
    end;

  var
    lLow, lHigh: PIfRVariant;
    lFrom, lTo, i: Longint;
    lOk: Boolean;
    lOld: TPSPascalParser;
  begin
    Result := NewVariant(aSet);
    lOld := FParser;
    FParser := aParser;
    try
      aParser.Next;
      while aParser.CurrTokenId <> CSTI_CloseBlock do
      begin
        lLow := ReadConstant(aParser, CSTI_CloseBlock);
        lHigh := nil;
        lFrom := 0;
        lOk := Member(lLow, lFrom);
        lTo := lFrom;
        if lOk and (aParser.CurrTokenId = CSTI_TwoDots) then
        begin
          aParser.Next;
          lHigh := ReadConstant(aParser, CSTI_CloseBlock);
          lOk := Member(lHigh, lTo);
        end;
        if lLow <> nil then
          DisposeVariant(lLow);
        if lHigh <> nil then
          DisposeVariant(lHigh);
        if not lOk or not (aParser.CurrTokenId in [CSTI_Comma, CSTI_CloseBlock]) then
        begin
          DisposeVariant(Result);
          Result := nil;
          exit;
        end;
        for i := lFrom to lTo do
          Set_MakeMember(i, Result.tstring);
        if aParser.CurrTokenId = CSTI_Comma then
          aParser.Next;
      end;
      aParser.Next;
    finally
      FParser := lOld;
    end;
  end;

var
  lParam: TPSParameterDecl;
  lValue: PIfRVariant;
  lParser: TPSPascalParser;
begin
  Result := True;
  if aParser.CurrTokenId <> CSTI_Equal then
  begin
    if (aFirst > 0) and aDecl.Params[aFirst - 1].HasDefault then
      Result := Refuse(ecCustomError, 'Default value required for ''' + aDecl.Params[aFirst].OrgName + '''');
    exit;
  end;
  lParam := aDecl.Params[aDecl.ParamCount - 1];
  if aFirst <> aDecl.ParamCount - 1 then
  begin
    Result := Refuse(ecCustomError, 'Parameter ''' + aDecl.Params[aFirst + 1].OrgName +
      ''' not allowed here due to default value');
    exit;
  end;
  if (lParam.Mode <> pmIn) or (lParam.aType = nil) then
  begin
    Result := Refuse(ecCustomError, 'Default parameter ''' + lParam.OrgName + ''' must be by-value or const');
    exit;
  end;
  aParser.Next;
  if aParser.CurrTokenId = CSTII_Nil then
  begin
    if not (GetTypeCopyLink(lParam.aType).BaseType in [btClass, btPointer, btProcPtr, btArray, btPChar, btPAnsiChar
      {$IFNDEF PS_NOINTERFACES}, btInterface{$ENDIF}{$IFNDEF PS_NOWIDESTRING}, btPWideChar{$ENDIF}]) and
      not IsScriptPointer(lParam.aType) then
    begin
      Result := Refuse(ecTypeMismatch, '');
      exit;
    end;
    aParser.Next;
  end else
  if (aParser.CurrTokenId = CSTI_OpenBlock) and (GetTypeCopyLink(lParam.aType).BaseType = btSet) then
  begin
    lValue := ReadSetDefault(TPSSetType(GetTypeCopyLink(lParam.aType)));
    if lValue = nil then
    begin
      Result := Refuse(ecTypeMismatch, '');
      exit;
    end;
    lParam.DefaultValue := lValue;
  end else
  begin
    { a host's declaration has a parser of its own, which a string constant
      is read through too }
    lParser := FParser;
    FParser := aParser;
    try
      lValue := ReadConstant(aParser, CSTI_CloseRound);
    finally
      FParser := lParser;
    end;
    if lValue = nil then
    begin
      Result := False;
      exit;
    end;
    if not IsCompatibleType(lParam.aType, lValue.FType, False) then
    begin
      DisposeVariant(lValue);
      Result := Refuse(ecTypeMismatch, '');
      exit;
    end;
    lParam.DefaultValue := lValue;
  end;
  lParam.HasDefault := True;
end;

function TPSPascalCompiler.ValidateParameters(BlockInfo: TPSBlockInfo; Params: TPSParameters; ParamTypes: TPSParametersDecl): boolean;
var
  i, c: Longint;
  pType: TPSType;
  lDefault: PIfRVariant;

begin
  UseProc(ParamTypes);
  c := 0;
  for i := 0 to ParamTypes.ParamCount -1 do
  begin
    while (c < Longint(Params.Count)) and (Params[c].Val = nil) do
      Inc(c);
    if (c >= Longint(Params.Count)) and ParamTypes.Params[i].HasDefault then
      { an argument left out: its default, as if written here }
      with Params.Add do
      begin
        lDefault := ParamTypes.Params[i].DefaultValue;
        if lDefault = nil then
          Val := TPSValueNil.Create
        else
        begin
          Val := TPSValueData.Create;
          TPSValueData(Val).Data := NewVariant(at2ut(lDefault.FType));
          CopyVariantContents(lDefault, TPSValueData(Val).Data);
        end;
        Val.SetParserPos(FParser);
      end;
    if c >= Longint(Params.Count) then
    begin
      MakeError('', ecInvalidnumberOfParameters, '');
      Result := False;
      exit;
    end;
    Params[c].ExpectedType := ParamTypes.Params[i].aType;
    Params[c].ParamMode := ParamTypes.Params[i].Mode;
    if ParamTypes.Params[i].Mode <> pmIn then
    begin
      if not (Params[c].Val is TPSValueVar) then
      begin
        with MakeError('', ecVariableExpected, '') do
        begin
          Row := Params[c].Val.Row;
          Col := Params[c].Val.Col;
          Pos := Params[c].Val.Pos;
        end;
        result := false;
        exit;
      end;
        PType := Params[c].ExpectedType;
        if (PType = nil) or ((PType.BaseType = btArray) and (TPSArrayType(PType).ArrayTypeNo = nil) and (GetTypeNo(BlockInfo, Params[c].Val).BaseType = btArray)) or
          (PType = FAnyString) then
        begin
          Params[c].ExpectedType := GetTypeNo(BlockInfo, Params[c].Val);
          if PType <> nil then
          if (Params[c].ExpectedType = nil) or not IsStringOrCharType(Params[c].ExpectedType.BaseType) then
          begin
            MakeError('', ecTypeMismatch, '');
            Result := False;
            exit;
          end;
          if PType <> nil then
          case Params[c].ExpectedType.BaseType of
            btChar: Params[c].ExpectedType := FindBaseType(btString);
            {$IFNDEF PS_NOWIDESTRING}
            btWideChar: Params[c].ExpectedType := FindBaseType(btUnicodeString);
            {$ENDIF !PS_NOWIDESTRING}
          end;          
        end else if (PType.BaseType = btArray) and (GetTypeNo(BlockInfo, Params[c].Val).BaseType = btArray) then
        begin
          if not IsSameScriptType(TPSArrayType(GetTypeNo(BlockInfo, Params[c].Val)).ArrayTypeNo, TPSArrayType(PType).ArrayTypeNo) then
          begin
            MakeError('', ecTypeMismatch, '');
            Result := False;
            exit;
          end;
        end else if IsVarInCompatible(PType, GetTypeNo(BlockInfo, Params[c].Val)) then
        begin
          MakeError('', ecTypeMismatch, '');
          Result := False;
          exit;
        end;
    end;
    Inc(c);
  end;
  for i := c to Params.Count -1 do
  begin
    if Params[i].Val <> nil then
    begin
      MakeError('', ecInvalidnumberOfParameters, '');
      Result := False;
      exit;
    end;
  end;
  Result := true;
end;

function TPSPascalCompiler.DoTypeBlock(FParser: TPSPascalParser): Boolean;
var
  VOrg,VName: tbtString;
  Attr: TPSAttributes;
  FType: TPSType;
  i: Longint;
  aAttribute: TPSAttribute;
  aAttributeType: TPSAttributeType;
begin
  Result := False;
  FParser.Next;
  repeat
    Attr := TPSAttributes.Create;
    if not ReadAttributes(Attr) then
    begin
      Attr.Free;
      exit;
    end;
    if (FParser.CurrTokenID = CSTII_Procedure) or (FParser.CurrTokenID = CSTII_Function) then
    begin
      Result := ProcessFunction(false, Attr);
      exit;
    end;
    if FParser.CurrTokenId <> CSTI_Identifier then
    begin
      MakeError('', ecIdentifierExpected, '');
      Attr.Free;
      exit;
    end;

    VName := FParser.GetToken;
    VOrg := FParser.OriginalToken;
    if IsDuplicate(VName, [dcTypes, dcProcs, dcVars])
       {$IFDEF PS_USESSUPPORT} or _DeclaredInModule(Self, VName, fModule){$ENDIF} then
    begin
      MakeError('', ecDuplicateIdentifier, FParser.OriginalToken);
      Attr.Free;
      exit;
    end;

    FParser.Next;
    if FParser.CurrTokenId <> CSTI_Equal then
    begin
      MakeError('', ecIsExpected, '');
      Attr.Free;
      exit;
    end;
    FParser.Next;
    FType := ReadType(VOrg, FParser);
    if Ftype = nil then
    begin
      Attr.Free;
      Exit;
    end;
    FType.Attributes.Assign(Attr, True);
    for i := 0 to FType.Attributes.Count -1 do
    begin
      aAttribute := FType.Attributes[i];
      aAttributeType := aAttribute.FAttribType;
      if (@aAttributeType.OnApplyAttributeToType <> nil) and
          not aAttributeType.OnApplyAttributeToType(Self, FType, aAttribute) then begin
        Attr.Free;
        Exit;
      end;
    end;
    Attr.Free;
    if FParser.CurrTokenID <> CSTI_Semicolon then
    begin
      MakeError('', ecSemicolonExpected, '');
      Exit;
    end;
    FParser.Next;
  until (FParser.CurrTokenId <> CSTI_Identifier) and (FParser.CurrTokenID <> FAttributesOpenTokenID);
  Result := True;
end;

procedure TPSPascalCompiler.Debug_WriteLine(BlockInfo: TPSBlockInfo);
begin
  Debug_WriteLine2(BlockInfo, False);
end;

procedure TPSPascalCompiler.Debug_WriteLine2(BlockInfo: TPSBlockInfo; IsProcExit: Boolean);
var
  b: Boolean;
begin
  if @FOnWriteLine2 <> nil then begin
    {$IFNDEF PS_USESSUPPORT}
    b := FOnWriteLine2(Self, FParser.CurrTokenPos, IsProcExit);
    {$ELSE}
    b := FOnWriteLine2(Self, FModule, FParser.CurrTokenPos, IsProcExit);
    {$ENDIF}
  end else if @FOnWriteLine <> nil then begin
    {$IFNDEF PS_USESSUPPORT}
    b := FOnWriteLine(Self, FParser.CurrTokenPos);
    {$ELSE}
    b := FOnWriteLine(Self, FModule, FParser.CurrTokenPos);
    {$ENDIF}
  end else
    b := true;
  if b then Debug_SavePosition(BlockInfo.ProcNo, BlockInfo.Proc);
end;


{ Every floating-point exception masked; returns the setting in force before,
  for _FpuRestore }
function _FpuMaskAll: Cardinal;
{$IF Defined(CPUX86) and not Defined(FPC)}
asm
  sub   esp, 4
  fnstcw word ptr [esp]
  movzx eax, word ptr [esp]
  or    word ptr [esp], $3F
  fldcw word ptr [esp]
  add   esp, 4
end;
{$ELSEIF Defined(CPUX64) and not Defined(FPC)}
var
  lCSR: Cardinal;
asm
  stmxcsr lCSR
  mov     eax, lCSR
  or      lCSR, $1F80
  ldmxcsr lCSR
end;
{$ELSEIF Defined(FPC) and Defined(CPUI386)}
{$PUSH}{$ASMMODE INTEL}
asm
  sub   esp, 4
  fnstcw word ptr [esp]
  movzx eax, word ptr [esp]
  or    word ptr [esp], $3F
  fldcw word ptr [esp]
  add   esp, 4
end;
{$POP}
{$ELSEIF Defined(FPC) and Defined(CPUX86_64)}
{$PUSH}{$ASMMODE INTEL}
var
  lCSR: Cardinal;
  {$IFNDEF MSWINDOWS}
  lCW: Word;
  {$ENDIF}
asm
  stmxcsr lCSR
  mov     eax, lCSR
  or      lCSR, $1F80
  ldmxcsr lCSR
  {$IFNDEF MSWINDOWS}
  { Extended is the x87's outside Windows: its control word too, in the high
    half; MXCSR has nothing above bit 15 }
  fnstcw  lCW
  movzx   edx, lCW
  shl     edx, 16
  or      eax, edx
  or      lCW, $3F
  fldcw   lCW
  {$ENDIF}
end;
{$POP}
{$ELSE}
begin
  Result := 0;
end;
{$IFEND}

{ The setting _FpuMaskAll returned in force again.  On x87 the exception flags
  are cleared first, so that one raised while they were masked does not trap on
  the next instruction.  The RTL's Default8087CW and DefaultMXCSR, which
  Set8087CW and SetMXCSR also write, are left alone }
procedure _FpuRestore(aSaved: Cardinal);
{$IF Defined(CPUX86) and not Defined(FPC)}
asm
  push  eax
  fnclex
  fldcw word ptr [esp]
  pop   eax
end;
{$ELSEIF Defined(CPUX64) and not Defined(FPC)}
var
  lCSR: Cardinal;
asm
  mov     lCSR, ecx
  ldmxcsr lCSR
end;
{$ELSEIF Defined(FPC) and Defined(CPUI386)}
{$PUSH}{$ASMMODE INTEL}
asm
  push  eax
  fnclex
  fldcw word ptr [esp]
  pop   eax
end;
{$POP}
{$ELSEIF Defined(FPC) and Defined(CPUX86_64)}
{$PUSH}{$ASMMODE INTEL}
var
  lCSR: Cardinal;
  {$IFNDEF MSWINDOWS}
  lCW: Word;
  {$ENDIF}
asm
  {$IFDEF MSWINDOWS}
  mov     lCSR, ecx
  {$ELSE}
  mov     lCSR, edi { System V passes the first parameter in RDI }
  and     lCSR, $FFFF
  { the x87's control word from the high half, its flags cleared first }
  mov     eax, edi
  shr     eax, 16
  mov     lCW, ax
  fnclex
  fldcw   lCW
  {$ENDIF}
  ldmxcsr lCSR
end;
{$POP}
{$ELSE}
begin
end;
{$IFEND}

{ s, a real literal, with an exponent of more than nine digits after its leading
  zeros cut to 999999999: the RTL's Val reads the exponent in 32 bits, so a
  longer one wraps -- 1e4294967296 reads as 1 -- and from 2147483648 Val reads
  outside a table of its own on Win32.  Only a mantissa of about a billion
  digits could bring such an exponent back into the range of a real type. }
function _RealWithBoundedExponent(const s: tbtString): tbtString;
var
  lIdx: Integer;
  lFirst: Integer;
begin
  Result := s;
  lFirst := 0;
  for lIdx := 1 to Length(s) do
    if (s[lIdx] = 'e') or (s[lIdx] = 'E') then
    begin
      lFirst := lIdx + 1;
      Break;
    end;
  if lFirst = 0 then
    Exit;
  if (lFirst <= Length(s)) and ((s[lFirst] = '+') or (s[lFirst] = '-')) then
    Inc(lFirst);
  while (lFirst < Length(s)) and (s[lFirst] = '0') do
    Inc(lFirst);
  if Length(s) - lFirst + 1 > 9 then
    Result := Copy(s, 1, lFirst - 1) + '999999999';
end;

{ aValue stored into aDest with the floating-point exceptions masked: past the
  range of Single it is +Inf or -Inf, as Delphi narrows a real constant -- under
  the default rounding mode; another can give a finite value instead }
procedure _NarrowToSingle(out aDest: Single; const aValue: Extended);
var
  lSaved: Cardinal;
begin
  lSaved := _FpuMaskAll;
  try
    aDest := aValue;
  finally
    _FpuRestore(lSaved);
  end;
end;

{ As _NarrowToSingle, for a Double: a narrowing where Extended is the wider
  type (Win32) }
procedure _NarrowToDouble(out aDest: Double; const aValue: Extended);
var
  lSaved: Cardinal;
begin
  lSaved := _FpuMaskAll;
  try
    aDest := aValue;
  finally
    _FpuRestore(lSaved);
  end;
end;

{ aValue, a finite Double, times 10000 rounded half to even into aRaw,
  computed exactly, as an 80-bit real computes it: a Double product loses the
  ten-thousandths past about 900000000000.  False past the range of Int64. }
function _DoubleToCurrencyRaw(const aValue: Double; out aRaw: Int64): Boolean;
var
  lBits, lMant, lRem, lHalf: Int64;
  lShift: Integer;
begin
  lBits := PInt64(@aValue)^;
  lShift := Integer((lBits shr 52) and $7FF);
  lMant := lBits and $000FFFFFFFFFFFFF;
  if lShift = 0 then
    lShift := 1
  else
    lMant := lMant or $0010000000000000;
  { aValue is lMant times 2 to the power lShift - 1075, so times 10000 it is
    lMant * 625 times 2 to the power lShift - 1071 }
  lMant := lMant * 625;
  lShift := lShift - 1071;
  Result := True;
  if lShift >= 0 then
  begin
    if (lShift > 62) or (lMant > High(Int64) shr lShift) then
    begin
      Result := False;
      exit;
    end;
    aRaw := lMant shl lShift;
  end else if lShift < -63 then
    aRaw := 0
  else
  begin
    aRaw := lMant shr -lShift;
    lRem := lMant - aRaw shl -lShift;
    lHalf := Int64(1) shl (-lShift - 1);
    if (lRem > lHalf) or ((lRem = lHalf) and (aRaw and 1 = 1)) then
      Inc(aRaw);
  end;
  if lBits < 0 then
    aRaw := -aRaw;
end;

{ aValue stored into aDest, a Currency, and True; False, with aDest not set,
  when it is no number, outside the range of Currency or its minimum,
  -922337203685477.5808, which Delphi refuses for a constant.  A NaN or an
  infinity is found by its exponent bits, so no comparison meets one; the work
  runs with the floating-point exceptions masked.  The value is rounded when it
  is stored, so the stored raw units are checked as well: a value that rounds
  onto the minimum is refused too. }
function _NarrowToCurrency(out aDest: Currency; const aValue: Extended): Boolean;
var
  lSaved: Cardinal;
  lScaled: Extended;
  lTop: Word;
  lDest: Currency;
begin
  lSaved := _FpuMaskAll;
  try
    lScaled := aValue * 10000;
    { the sign and exponent are the top 16 bits, of an 80-bit or a 64-bit real }
    Move((PAnsiChar(@lScaled) + SizeOf(Extended) - 2)^, lTop, SizeOf(lTop));
    if SizeOf(Extended) = 10 then
    begin
      Result := (lTop and $7FFF <> $7FFF) and (lScaled > -9223372036854775808.0) and
        (lScaled < 9223372036854775807.5);
      if Result then
        lDest := aValue;
    end else
      { where Extended is a Double (Win64) the value is converted exactly:
        Currency := aValue multiplies Doubles }
      Result := (lTop and $7FF0 <> $7FF0) and _DoubleToCurrencyRaw(aValue, PInt64(@lDest)^);
    if Result then
    begin
      Result := PInt64(@lDest)^ <> Low(Int64);
      if Result then
        aDest := lDest;
    end;
  finally
    _FpuRestore(lSaved);
  end;
end;

{ Whether aValue, an integer, is in the range of Currency.  An integer is checked
  as an integer and stored as one: through a real it would lose digits where
  Extended is a Double (Win64). }
function _IntFitsCurrency(const aValue: Int64): Boolean;
begin
  Result := (aValue >= -922337203685477) and (aValue <= 922337203685477);
end;

{ aText, a real literal's text with a '-' before it when negated -- digits
  with at most one point, then perhaps an exponent, as the parser reads a
  real -- as a Currency: its decimal value rounded half to even at the fourth
  decimal, exactly, as Delphi converts such a constant: a real is a Double on
  Win64, which holds neither every such value nor more than about sixteen
  digits.  aInexact True when a digit other than 0 was rounded off.  False,
  with aDest not set, when its exact value is past 922337203685477.5807
  either way, though it may round back into the range: so the minimum,
  -922337203685477.5808, is refused too, as _NarrowToCurrency refuses it;
  and for a text within 64 characters of the longest string, whose counts
  below would pass the range of an Integer }
function _TextToCurrency(const aText: tbtString; out aDest: Currency; out aInexact: Boolean): Boolean;
var
  lIdx, lLen, lExpAt, lPointAt, lFraction, lKeep, lDigitIdx, lDigit: Integer;
  lExp, lKeepAll: Int64;
  lNeg, lExpNeg, lUp: Boolean;
  lDigits: tbtString;
  lRaw: Int64;
begin
  Result := False;
  aInexact := False;
  lLen := Length(aText);
  if lLen > High(Integer) - 64 then
    exit;
  lNeg := aText[1] = '-';
  lIdx := 1;
  if lNeg then
    Inc(lIdx);
  { the digits, and how many follow the point }
  lExpAt := lIdx;
  while (lExpAt <= lLen) and not (aText[lExpAt] in ['e', 'E']) do
    Inc(lExpAt);
  lDigits := Copy(aText, lIdx, lExpAt - lIdx);
  lFraction := 0;
  lPointAt := Pos('.', lDigits);
  if lPointAt > 0 then
  begin
    lFraction := Length(lDigits) - lPointAt;
    Delete(lDigits, lPointAt, 1);
  end;
  lIdx := lExpAt;
  lExp := 0;
  if lIdx <= lLen then
  begin
    { the exponent: e, perhaps a sign, digits }
    Inc(lIdx);
    lExpNeg := aText[lIdx] = '-';
    if aText[lIdx] in ['+', '-'] then
      Inc(lIdx);
    while lIdx <= lLen do
    begin
      { an exponent past the text's own length by this much decides the value
        whatever its other digits -- past the range, or rounded to 0 -- as no
        run of zeros in the text can make up for it; held in an Int64, it
        cannot wrap however long the text }
      if lExp <= lLen + 25 then
        lExp := lExp * 10 + Ord(aText[lIdx]) - Ord('0');
      Inc(lIdx);
    end;
    if lExpNeg then
      lExp := -lExp;
  end;
  { the value times 10000 is lDigits times 10 to the power lExp - lFraction + 4:
    its first lKeep digits are the integer part, the rest are rounded off.
    Past 20 digits more than the text holds the value is past the range or 0,
    and before its first digit no digit is kept, whatever the count }
  lKeepAll := Length(lDigits) + lExp - lFraction + 4;
  if lKeepAll > Length(lDigits) + 20 then
    lKeep := Length(lDigits) + 20
  else if lKeepAll < -1 then
    lKeep := -1
  else
    lKeep := lKeepAll;
  lRaw := 0;
  for lDigitIdx := 1 to lKeep do
  begin
    if lDigitIdx <= Length(lDigits) then
      lDigit := Ord(lDigits[lDigitIdx]) - Ord('0')
    else
      lDigit := 0;
    if lRaw > (High(Int64) - lDigit) div 10 then
      exit;
    lRaw := lRaw * 10 + lDigit;
  end;
  lDigitIdx := lKeep + 1;
  if lDigitIdx < 1 then
    lDigitIdx := 1;
  while (lDigitIdx <= Length(lDigits)) and not aInexact do
  begin
    aInexact := lDigits[lDigitIdx] <> '0';
    Inc(lDigitIdx);
  end;
  { past the largest Currency, though it may round back onto it }
  if aInexact and (lRaw = High(Int64)) then
    exit;
  if (lKeep >= 0) and (lKeep < Length(lDigits)) then
  begin
    lDigit := Ord(lDigits[lKeep + 1]) - Ord('0');
    if lDigit <> 5 then
      lUp := lDigit > 5
    else
    begin
      { a tie goes to the even neighbour; a digit other than 0 after the 5
        makes it no tie }
      lUp := lRaw and 1 = 1;
      lDigitIdx := lKeep + 2;
      while not lUp and (lDigitIdx <= Length(lDigits)) do
      begin
        lUp := lDigits[lDigitIdx] <> '0';
        Inc(lDigitIdx);
      end;
    end;
    if lUp then
      Inc(lRaw);
  end;
  if lNeg then
    lRaw := -lRaw;
  PInt64(@aDest)^ := lRaw;
  Result := True;
end;

{ aValue, a real constant, into aDest as _NarrowToCurrency puts it -- but from
  aText, the literal it was read from, when it has one }
function _NarrowRealToCurrency(out aDest: Currency; const aValue: Extended; const aText: tbtString): Boolean;
var
  lInexact: Boolean;
begin
  if aText <> '' then
    Result := _TextToCurrency(aText, aDest, lInexact)
  else
    Result := _NarrowToCurrency(aDest, aValue);
end;

{ aText, a real literal's text, negated; '' stays '' }
function _NegatedRealText(const aText: tbtString): tbtString;
begin
  if aText = '' then
    Result := ''
  else if aText[1] = '-' then
    Result := Copy(aText, 2, MaxInt)
  else
    Result := '-' + aText;
end;

{ aConst's real literal text while the constant still holds the value that
  text was read as; '' once a host has given it another value or type, as
  its setters and its Value property let it }
function _ConstantRealText(aConst: TPSConstant): tbtString;
begin
  if (aConst.FRealText <> '') and (aConst.Value.FType.BaseType = btExtended) and
    CompareMem(@aConst.Value.textended, @aConst.FRealTextValue, SizeOf(Extended)) then
    Result := aConst.FRealText
  else
    Result := '';
end;

{ aVal as a Currency, into aDest, when it is a real literal -- or a constant
  declared as one -- whose value a Currency holds exactly, no digit rounded
  off: Delphi adds such a constant to a Currency, or takes it from one, as a
  Currency, and any other as a real }
function _ExactCurrencyLiteral(aVal: TPSValue; out aDest: Currency): Boolean;
var
  lInexact: Boolean;
begin
  Result := (aVal.ClassType = TPSValueData) and (TPSValueData(aVal).FRealText <> '') and
    _TextToCurrency(TPSValueData(aVal).FRealText, aDest, lInexact) and not lInexact;
end;

{ The folding of a binary operation of constants, DoPreCalc, with the
  floating-point exceptions masked, as Delphi folds a constant: past the range
  of a real type the result is +Inf or -Inf, and an operation without a number
  for its answer gives a NaN.  Under the host's setting such a constant would
  stop the compile where the exception is unmasked, and a Currency past its
  range would be a wrong value where it is masked. }
function TPSPascalCompiler.PreCalc(FUseUsedTypes: Boolean; Var1Mod: Byte; var1: PIFRVariant; Var2Mod: Byte; Var2: PIfRVariant; Cmd: TPSBinOperatorType; Pos, Row, Col: Cardinal): Boolean;
var
  lSaved: Cardinal;
begin
  lSaved := _FpuMaskAll;
  try
    Result := DoPreCalc(FUseUsedTypes, Var1Mod, var1, Var2Mod, Var2, Cmd, Pos, Row, Col);
  finally
    _FpuRestore(lSaved);
  end;
end;

{ A literal past the range of Extended is +Inf, and one below it 0, however long
  its exponent, under the default rounding mode: Val reads it with the
  floating-point exceptions masked.  On Win64 Val also writes the RTL's
  DefaultMXCSR from the setting in force, which the RTL puts in force after a
  floating-point exception: it is put back }
function TPSPascalCompiler.ReadReal(const s: tbtString): PIfRVariant;
var
  C: Integer;
  lSaved: Cardinal;
  {$IF Defined(CPUX64) and not Defined(FPC)}
  lDefault: Cardinal;
  {$IFEND}
begin
  New(Result);
  InitializeVariant(Result, FindBaseType(btExtended));
  {$IF Defined(CPUX64) and not Defined(FPC)}
  lDefault := DefaultMXCSR;
  {$IFEND}
  lSaved := _FpuMaskAll;
  try
    Val(string(_RealWithBoundedExponent(s)), Result^.textended, C);
  finally
    _FpuRestore(lSaved);
    {$IF Defined(CPUX64) and not Defined(FPC)}
    DefaultMXCSR := lDefault;
    {$IFEND}
  end;
end;

function TPSPascalCompiler.ReadString: PIfRVariant;
{ lBytes is the literal as a tbtString: a character literal up to #255 the byte
  it names, as Delphi and Free Pascal make it for an AnsiChar or AnsiString
  whatever the code page; temp3 the literal as Unicode, kept when wchar }
{$IFNDEF PS_NOWIDESTRING}var wchar: Boolean; lBytes: tbtString;{$ENDIF}

  function ParseString({$IFNDEF PS_NOWIDESTRING}var res: tbtunicodestring{$ELSE}var res: tbtString{$ENDIF}): Boolean;
  var
    temp3: {$IFNDEF PS_NOWIDESTRING}tbtunicodestring{$ELSE}tbtString{$ENDIF};

    { Appends the text of character literal s, #n or #$n, to temp3: one character
      up to $FFFF, and from $10000 to $10FFFF the surrogate pair, as Delphi makes
      it.  A value past $10FFFF is refused, as Delphi refuses it.  The value is
      checked digit by digit, so it never overflows. }
    function ChrToStr(s: tbtString): Boolean;
    var
      w: Longint;
      lIdx: Longint;
      lBase: Longint;
      lDigit: Longint;
      {$IFNDEF PS_NOWIDESTRING}lChar: widechar; lAnsi: tbtAnsiString; lWide: tbtunicodestring;{$ENDIF}
    begin
      Result := False;
      if (Length(s) > 1) and (s[2] = '$') then
      begin
        lBase := 16;
        lIdx := 3;
      end else
      begin
        lBase := 10;
        lIdx := 2;
      end;
      w := 0;
      while lIdx <= Length(s) do
      begin
        case s[lIdx] of
          '0'..'9': lDigit := Ord(s[lIdx]) - Ord('0');
          'A'..'F': lDigit := Ord(s[lIdx]) - Ord('A') + 10;
          'a'..'f': lDigit := Ord(s[lIdx]) - Ord('a') + 10;
        else
          lDigit := lBase;
        end;
        if lDigit < lBase then
          w := w * lBase + lDigit;
        if (lDigit >= lBase) or (w > $10FFFF) then
        begin
          MakeError('', ecCharError, '');
          Exit;
        end;
        Inc(lIdx);
      end;
      {$IFNDEF PS_NOWIDESTRING}
      if w > $FFFF then
      begin
        Dec(w, $10000);
        temp3 := temp3 + widechar($D800 + (w shr 10)) + widechar($DC00 + (w and $3FF));
        wchar := true;
      end else
      begin
        lChar := widechar(w);
        if w > $FF then
          wchar := true
        else
        begin
          { as a character, a code up to 255 is what the ANSI code page has for
            that byte, as Delphi takes it from the source's: #$80 is U+20AC on
            cp1252, U+0402 on cp1251; where the byte alone is none (UTF-8),
            the code point, as Free Pascal has it }
          lAnsi := tbtAnsiString(AnsiChar(w));
          lWide := tbtunicodestring(lAnsi);
          if (Length(lWide) = 1) and (tbtAnsiString(lWide) = lAnsi) then
            lChar := lWide[1];
          {$IF SizeOf(TbtChar) = 1}
          lBytes := lBytes + tbtchar(w);
          {$ELSE}
          lBytes := lBytes + lChar;
          {$IFEND}
        end;
        temp3 := temp3 + lChar;
      end;
      {$ELSE}
      temp3 := temp3 + tbtchar(w);
      {$ENDIF}
      Result := True;
    end;

    function PString(s: tbtString): tbtString;
    var
      i: Longint;
    begin
      s := copy(s, 2, Length(s) - 2);
      i := length(s);
      while i > 0 do
      begin
        if (i < length(s)) and (s[i] = #39) and (s[i + 1] = #39) then
        begin
          Delete(s, i, 1);
          dec(i);
        end;
        dec(i);
      end;
      PString := s;
    end;
  var
    lastwasstring: Boolean;
  begin
    temp3 := '';
    {$IFNDEF PS_NOWIDESTRING}lBytes := '';{$ENDIF}
    while (FParser.CurrTokenId = CSTI_String) or (FParser.CurrTokenId = CSTI_Char) do
    begin
      lastwasstring := FParser.CurrTokenId = CSTI_String;
      if FParser.CurrTokenId = CSTI_String then
      begin
        if UTF8Decode then
        begin
        temp3 := temp3 + {$IFNDEF PS_NOWIDESTRING}{$IFDEF DELPHI6UP}System.{$IFDEF DELPHI2009UP}{$IFDEF FPC}UTF8Decode{$ELSE}UTF8ToWidestring{$ENDIF}{$ELSE}UTF8Decode{$ENDIF}{$ENDIF}{$ENDIF}(PString(FParser.GetToken));
        {$IFNDEF PS_NOWIDESTRING}wchar:=true;{$ENDIF}
        end else
        begin
          temp3 := temp3 + {$IFNDEF PS_NOWIDESTRING}tbtUnicodestring{$ENDIF}(PString(FParser.GetToken));
          {$IFNDEF PS_NOWIDESTRING}lBytes := lBytes + PString(FParser.GetToken);{$ENDIF}
        end;

        FParser.Next;
        if FParser.CurrTokenId = CSTI_String then
        begin
          temp3 := temp3 + #39;
          {$IFNDEF PS_NOWIDESTRING}lBytes := lBytes + #39;{$ENDIF}
        end;
      end {if}
      else
      begin
        if not ChrToStr(FParser.GetToken) then
        begin
          result := false;
          exit;
        end;
        FParser.Next;
      end; {else if}
      if  lastwasstring and (FParser.CurrTokenId = CSTI_String) then
      begin
        MakeError('', ecSyntaxError, '');
        result := false;
        exit;
      end;
    end; {while}
    res := temp3;
    result := true;
  end;
var
{$IFNDEF PS_NOWIDESTRING}
  w: tbtunicodestring;
{$ENDIF}
  s: tbtString;
begin
  {$IFNDEF PS_NOWIDESTRING}wchar:=false;{$ENDIF}
  if not ParseString({$IFDEF PS_NOWIDESTRING} s {$ELSE}  w {$ENDIF}) then
  begin
    result := nil;
    exit;
  end;
{$IFNDEF PS_NOWIDESTRING}
  if wchar then
  begin
    New(Result);
    if Length(w) = 1 then
    begin
      InitializeVariant(Result, at2ut(FindBaseType(btwidechar)));
      Result^.twidechar := w[1];
    end else begin
      InitializeVariant(Result, at2ut(FindBaseType(btUnicodeString)));
      tbtunicodestring(Result^.tunistring) := w;
     end;
  end else begin
    s := lBytes;
{$ENDIF}
    New(Result);
    if Length(s) = 1 then
    begin
      InitializeVariant(Result, at2ut(FindBaseType(btchar)));
      Result^.tchar := s[1];
    end else begin
      InitializeVariant(Result, at2ut(FindBaseType(btstring)));
      tbtstring(Result^.tstring) := s;
    end;
{$IFNDEF PS_NOWIDESTRING}
  end;
{$ENDIF}
end;


{ Whether aText, an integer literal without a sign -- decimal, or hexadecimal
  after a '$' -- is at most High(UInt64) }
function _LiteralFitsUInt64(const aText: tbtString): Boolean;
var
  lIdx: Integer;
  lHex: Boolean;
begin
  lHex := (aText <> '') and (aText[1] = '$');
  lIdx := 1;
  if lHex then
    Inc(lIdx);
  while (lIdx < Length(aText)) and (aText[lIdx] = '0') do
    Inc(lIdx);
  if (aText = '') or (aText[1] = '-') then
    Result := False
  else if lHex then
    Result := Length(aText) - lIdx + 1 <= 16
  else
    Result := (Length(aText) - lIdx + 1 < 20)
      or ((Length(aText) - lIdx + 1 = 20) and (Copy(aText, lIdx, 20) <= '18446744073709551615'));
end;

{ Note: 's' may start with '-' when called from unary minus handling.  nil,
  after an error, for a literal no 64-bit integer holds }
function TPSPascalCompiler.ReadInteger(const s: tbtString): PIfRVariant;
var
  R: {$IFNDEF PS_NOINT64}Int64;{$ELSE}Longint;{$ENDIF}
  {$IFNDEF PS_NOUINT64}
  U: UInt64;
  Code: Integer;
  {$ENDIF}
begin
  New(Result);
{$IFNDEF PS_NOINT64}
  Val(string(s), r, Code);
  { a '$' with no digits is 0, as in Delphi }
  if (Code <> 0) and ((s = '$') or (s = '-$')) then
  begin
    r := 0;
    Code := 0;
  end;
  {$IFNDEF PS_NOUINT64}
  if (Code = 0) and (r < 0) and (s[1] = '$') then
  begin
    { a hex literal past High(Int64) is a UInt64, as in Delphi }
    InitializeVariant(Result, at2ut(FindBaseType(btu64)));
    Result^.tu64 := UInt64(r);
  end else
  {$ENDIF}
  if Code = 0 then
  begin
    { r will be negative when 's' starts with '-' }
    if (r >= Low(TbtS32)) and (r <= High(TbtS32)) then
    begin
      InitializeVariant(Result, at2ut(FindBaseType(bts32)));
      Result^.ts32 := r;
    end else if (r >= Low(TbtU32)) and (r <= High(TbtU32)) then
    begin
      InitializeVariant(Result, at2ut(FindBaseType(btu32)));
      Result^.tu32 := r;
    end else
    begin
      InitializeVariant(Result, at2ut(FindBaseType(bts64)));
      Result^.ts64 := r;
    end;
  end{$IFNDEF PS_NOUINT64} else
  begin
    { Val is no test of the range here: on Delphi XE4 to 10.1 Berlin the RTL's
      UInt64 Val takes 18446744073709551616 as 0 }
    if _LiteralFitsUInt64(s) then
      {$IF CompilerVersion < 23}
      Code := ValUInt64(string(s), U) { Val reads an Int64 before XE2 }
      {$ELSE}
      Val(string(s), U, Code)
      {$IFEND}
    else
      Code := 1;
    if Code = 0 then
    begin
      InitializeVariant(Result, at2ut(FindBaseType(btu64)));
      Result^.tu64 := U;
    end else
    begin
      { refused, as Delphi refuses it }
      Dispose(Result);
      Result := nil;
      MakeError('', ecCustomError, tbtstring(RPS_IntegerConstantTooLarge));
    end;
  end{$ENDIF};  
{$ELSE}
  r := StrToIntDef(s, 0);
  InitializeVariant(Result, at2ut(FindBaseType(bts32)));
  Result^.ts32 := r;
{$ENDIF PS_NOINT64}
end;

function TPSPascalCompiler.ProcessSub(BlockInfo: TPSBlockInfo): Boolean;

  function AllocStackReg2(MType: TPSType): TPSValue;
  var
    x: TPSProcVar;
  begin
{$IFDEF DEBUG_INT3}
    if (mtype = nil) or (not mtype.Used) then asm int 3; end;
{$ENDIF DEBUG_INT3}
    x := TPSProcVar.Create;
    {$IFDEF PS_USESSUPPORT}
    x.DeclareUnit:=fModule;
    {$ENDIF}
    x.DeclarePos := FParser.CurrTokenPos;
    x.DeclareRow := FParser.Row;
    x.DeclareCol := FParser.Col;
    x.Name := '';
    x.AType := MType;
    x.Use;
    BlockInfo.Proc.ProcVars.Add(x);
    Result := TPSValueAllocatedStackVar.Create;
    Result.SetParserPos(FParser);
    TPSValueAllocatedStackVar(Result).Proc := BlockInfo.Proc;
    with TPSValueAllocatedStackVar(Result) do
    begin
      LocalVarNo := proc.ProcVars.Count -1;
    end;
  end;

  function AllocStackReg(MType: TPSType): TPSValue;
  begin
    Result := AllocStackReg2(MType);
    BlockWriteByte(BlockInfo, Cm_Pt);
    BlockWriteLong(BlockInfo, MType.FinalTypeNo);
  end;

  function AllocPointer(MDestType: TPSType): TPSValue;
  begin
    Result := AllocStackReg(at2ut(FindBaseType(btPointer)));
    TPSProcVar(BlockInfo.Proc.ProcVars[TPSValueAllocatedStackVar(Result).LocalVarNo]).AType := MDestType;
  end;

  function WriteCalculation(InData, OutReg: TPSValue): Boolean; forward;
  function PreWriteOutRec(var X: TPSValue; FArrType: TPSType): Boolean; forward;
  function WriteOutRec(x: TPSValue; AllowData: Boolean): Boolean; forward;
  procedure AfterWriteOutRec(var x: TPSValue); forward;

  { @P of a script's overload into a procedural type: the overload that fits it }
  function FitProcPtr(aType: TPSType; aVal: TPSValueProcPtr): Boolean;
  var
    l: Longint;
    lProc: TPSInternalProcedure;
  begin
    Result := CheckCompatProc(aType, aVal.ProcPtr);
    if Result or (TPSProcedure(FProcs[aVal.ProcPtr]).ClassType <> TPSInternalProcedure) then
      exit;
    lProc := FProcs[aVal.ProcPtr];
    if not lProc.Decl.Overload then
      exit;
    for l := 0 to FProcs.Count - 1 do
      if (TPSProcedure(FProcs[l]).ClassType = TPSInternalProcedure) and (TPSInternalProcedure(FProcs[l]).Name = lProc.Name) and
        TPSInternalProcedure(FProcs[l]).Decl.Overload and CheckCompatProc(aType, l) then
      begin
        aVal.ProcPtr := l;
        Result := True;
        exit;
      end;
  end;

  function CheckCompatType(V1, v2: TPSValue; aEnumAsInt: Boolean = False): Boolean;
  var
    p1, P2: TPSType;
  begin
    p1 := GetTypeNo(BlockInfo, V1);
    P2 := GetTypeNo(BlockInfo, v2);
    if (p1 = nil) or (p2 = nil) then
    begin
      if ((p1 <> nil) and ({$IFNDEF PS_NOINTERFACES}(p1.ClassType = TPSInterfaceType) or {$ENDIF}(p1.BaseType = btProcPtr) or
        IsScriptPointer(p1)) and (v2.ClassType = TPSValueNil)) or
        ((p2 <> nil) and ({$IFNDEF PS_NOINTERFACES}(p2.ClassType = TPSInterfaceType) or {$ENDIF}(p2.BaseType = btProcPtr) or
        IsScriptPointer(p2)) and (v1.ClassType = TPSValueNil)) then
      begin
        Result := True;
        exit;
      end else
      if ((p1 <> nil) and ({$IFNDEF PS_NOINTERFACES}(p1.ClassType = TPSInterfaceType) or {$ENDIF}(p1.ClassType = TPSClassType)) and (v2.ClassType = TPSValueNil)) or
        ((p2 <> nil) and ({$IFNDEF PS_NOINTERFACES}(p2.ClassType = TPSInterfaceType) or {$ENDIF}(p2.ClassType = TPSClassType)) and (v1.ClassType = TPSValueNil)) then
      begin
        Result := True;
        exit;
      end else
      if ((p1 <> nil) and ({$IFNDEF PS_NOINTERFACES}(p1.ClassType = TPSInterfaceType) or {$ENDIF}(p1.ClassType = TPSUndefinedClassType)) and (v2.ClassType = TPSValueNil)) or
        ((p2 <> nil) and ({$IFNDEF PS_NOINTERFACES}(p2.ClassType = TPSInterfaceType) or {$ENDIF}(p2.ClassType = TPSUndefinedClassType)) and (v1.ClassType = TPSValueNil)) then
      begin
        Result := True;
        exit;
      end else
      if (v1.ClassType = TPSValueProcPtr) and (p2 <> nil) and (p2.BaseType = btProcPtr) then
      begin
        Result := FitProcPtr(p2, TPSValueProcPtr(v1));
        exit;
      end else if (v2.ClassType = TPSValueProcPtr) and (p1 <> nil) and (p1.BaseType = btProcPtr) then
      begin
        Result := FitProcPtr(p1, TPSValueProcPtr(v2));
        exit;
      end;
      Result := False;
    end else
    { an array constructor into a set or a dynamic array: its elements are checked one by one where it is built
      (its own type, array of Variant, stands for any element; a script's Pointer takes no Variant) }
    if (p1 <> nil) and (p1.BaseType in [btSet, btArray]) and (v2 is TPSValueArray) then
    begin
      Result := True;
    end else
      Result := IsCompatibleType(p1, p2, False, aEnumAsInt);
  end;

  function _ProcessFunction(ProcCall: TPSValueProc; ResultRegister: TPSValue): Boolean; forward;
  function ProcessFunction2(ProcNo: Cardinal; Par: TPSParameters; ResultReg: TPSValue): Boolean;
  var
    Temp: TPSValueProcNo;
    i: Integer;
  begin
    Temp := TPSValueProcNo.Create;
    Temp.Parameters := Par;
    Temp.ProcNo := ProcNo;
    if TObject(FProcs[ProcNo]).ClassType = TPSInternalProcedure then
      Temp.ResultType := TPSInternalProcedure(FProcs[ProcNo]).Decl.Result
    else
      Temp.ResultType := TPSExternalProcedure(FProcs[ProcNo]).RegProc.Decl.Result;
    if (Temp.ResultType <> nil) and (Temp.ResultType = FAnyString) then begin // workaround to make the result type match
      for i := 0 to Par.Count -1 do begin
        if Par[i].ExpectedType.BaseType in [btString, btAnsiString{$IFNDEF PS_NOWIDESTRING}, btWideString, btUnicodeString{$ENDIF}] then
          Temp.ResultType := Par[i].ExpectedType;
      end;
    end;
    Result := _ProcessFunction(Temp, ResultReg);
    Temp.Parameters := nil;
    Temp.Free;
  end;

  function MakeNil(NilPos, NilRow, nilCol: Cardinal;ivar: TPSValue): Boolean;
  var
    Procno: Cardinal;
    PF: TPSType;
    Par: TPSParameters;
    lZero: TPSValue;
  begin
    Pf := GetTypeNo(BlockInfo, IVar);
    if not (Ivar is TPSValueVar) then
    begin
      with MakeError('', ecTypeMismatch, '') do
      begin
        FPosition := nilPos;
        FRow := NilRow;
        FCol := nilCol;
      end;
      Result := False;
      exit;
    end;
    if (pf.BaseType = btProcPtr) then
    begin
      Result := True;
    end else
    if IsScriptPointer(pf) then
    begin
      { a script's Pointer is a number: nil is its zero }
      lZero := TPSValueData.Create;
      try
        TPSValueData(lZero).Data := NewVariant(pf);
        if not PreWriteOutRec(iVar, nil) then
        begin
          Result := False;
          exit;
        end;
        BlockWriteByte(BlockInfo, CM_A);
        WriteOutRec(ivar, False);
        WriteOutRec(lZero, True);
        AfterWriteOutRec(ivar);
        Result := True;
      finally
        lZero.Free;
      end;
    end else
    if (pf.BaseType = btString) or (pf.BaseType = btPChar) or (pf.BaseType = btAnsiString) or (pf.BaseType = btPAnsiChar) then
    begin
      if not PreWriteOutRec(iVar, nil) then
      begin
        Result := false;
        exit;
      end;
      BlockWriteByte(BlockInfo, CM_A);
      WriteOutRec(ivar, False);
      BlockWriteByte(BlockInfo, 1);
      BlockWriteLong(BlockInfo, GetTypeNo(BlockInfo, IVar).FinalTypeNo);
      BlockWriteLong(BlockInfo, 0); //empty tbtString
      AfterWriteOutRec(ivar);
      Result := True;
    {$IFNDEF PS_NOWIDESTRING}
    end else if (pf.BaseType = btUnicodeString) or (pf.BaseType = btWideString) or (pf.BaseType = btPWideChar) then
    begin
      if not PreWriteOutRec(iVar, nil) then
      begin
        Result := False;
        Exit;
      end;
      BlockWriteByte(BlockInfo, CM_A);
      WriteOutRec(ivar, False);
      BlockWriteByte(BlockInfo, 1);
      BlockWriteLong(BlockInfo, GetTypeNo(BlockInfo, IVar).FinalTypeNo);
      BlockWriteLong(BlockInfo, 0); //empty tbtWideString
      AfterWriteOutRec(ivar);
      Result := True;
    {$ENDIF PS_NOWIDESTRING}
    end else if (pf.BaseType = btClass) {$IFNDEF PS_NOINTERFACES}or (pf.BaseType = btInterface){$ENDIF} then
    begin
{$IFNDEF PS_NOINTERFACES}
      if (pf.BaseType = btClass) then
{$ENDIF}
      begin
        if not TPSClassType(pf).Cl.SetNil(ProcNo) then
        begin
          with MakeError('', ecTypeMismatch, '') do
          begin
            FPosition := nilPos;
            FRow := NilRow;
            FCol := nilCol;
          end;
          Result := False;
          exit;
        end;
{$IFNDEF PS_NOINTERFACES}
      end else
      begin
        if not TPSInterfaceType(pf).Intf.SetNil(ProcNo) then
        begin
          with MakeError('', ecTypeMismatch, '') do
          begin
            FPosition := nilPos;
            FRow := NilRow;
            FCol := nilCol;
          end;
          Result := False;
          exit;
        end;
      end;
{$ENDIF}
      Par := TPSParameters.Create;
      with par.Add do
      begin
        Val := IVar;
        ExpectedType := GetTypeNo(BlockInfo, ivar);
{$IFDEF DEBUG_INT3}
        if not ExpectedType.Used then asm int 3; end;
{$ENDIF DEBUG_INT3}
        ParamMode := pmInOut;
      end;
      Result := ProcessFunction2(ProcNo, Par, nil);

      Par[0].Val := nil; // don't free IVAR

      Par.Free;
    end else if pf.BaseType = btExtClass then
    begin
      if not TPSUndefinedClassType(pf).ExtClass.SetNil(ProcNo) then
      begin
        with MakeError('', ecTypeMismatch, '') do
        begin
          FPosition := nilPos;
          FRow := NilRow;
          FCol := nilCol;
        end;
        Result := False;
        exit;
      end;
      Par := TPSParameters.Create;
      with par.Add do
      begin
        Val := IVar;
        ExpectedType := GetTypeNo(BlockInfo, ivar);
        ParamMode := pmInOut;
      end;
      Result := ProcessFunction2(ProcNo, Par, nil);

      Par[0].Val := nil; // don't free IVAR

      Par.Free;
    end else begin
      with MakeError('', ecTypeMismatch, '') do
      begin
        FPosition := nilPos;
        FRow := NilRow;
        FCol := nilCol;
      end;
      Result := False;
    end;
  end;
  { the type of a value of a ByteBool, WordBool or LongBool type (any Boolean type but Boolean itself), else
    nil }
  function _WideBoolType(aVal: TPSValue): TPSType;
  begin
    Result := GetTypeNo(BlockInfo, aVal);
    if Result <> nil then
      Result := GetTypeCopyLink(Result);
    if (Result <> nil) and ((Result = FDefaultBoolType) or not IsBoolean(Result)) then
      Result := nil;
  end;

  { the type of a value of any Boolean type, else nil }
  function _BoolType(aVal: TPSValue): TPSType;
  begin
    Result := GetTypeNo(BlockInfo, aVal);
    if Result <> nil then
      Result := GetTypeCopyLink(Result);
    if (Result <> nil) and not IsBoolean(Result) then
      Result := nil;
  end;

  { a constant whose bits are all zero -- a ByteBool, WordBool or LongBool False, which an integer operation
    compares exactly as its truth would }
  function _IsZeroData(aVal: TPSValue): Boolean;
  begin
    Result := (aVal is TPSValueData) and (TPSValueData(aVal).Data <> nil) and (TPSValueData(aVal).Data^.tu32 = 0);
  end;

  { a replacement the comparison cleanup unwraps and frees (without ValuesAllocatedBeforeOutput): lent to a new
    expression, it would be freed under the expression that owns it }
  function _IsUnwrappedReplace(aVal: TPSValue): Boolean;
  begin
    Result := (aVal is TPSValueReplace) and not TPSValueReplace(aVal).ValuesAllocatedBeforeOutput;
  end;

  { `aVal <> 0` in aVal's own type, a Boolean: the truth of a ByteBool, WordBool or LongBool value. aVal is
    borrowed -- clear Val1 before freeing the result }
  function _BoolTruth(aVal: TPSValue; aType: TPSType): TPSBinValueOp;
  var
    lZero: TPSValueData;
  begin
    lZero := TPSValueData.Create;
    lZero.Pos := aVal.Pos;
    lZero.Row := aVal.Row;
    lZero.Col := aVal.Col;
    lZero.Data := NewVariant(aType);
    Result := TPSBinValueOp.Create;
    Result.Pos := aVal.Pos;
    Result.Row := aVal.Row;
    Result.Col := aVal.Col;
    Result.Operator := otNotEqual;
    Result.aType := at2ut(FDefaultBoolType);
    Result.Val1 := aVal;
    Result.Val2 := lZero;
  end;

  function DoBinCalc(BVal: TPSBinValueOp; Output: TPSValue): Boolean;
  var
    tmpp, tmpc: TPSValue;
    lCurOp: TPSValueData;
    lSavedOp: TPSValue;
    lCur: Currency;
    jend, jover: Cardinal;
    procno: Cardinal;
    lBool1, lBool2: TPSType;
    lA, lB, lOp: TPSBinValueOp;
    lPrepOut, lPrep1, lPrep2: Boolean;

  begin
    { two values of Boolean types, at least one of them not Boolean itself: as in Delphi, a ByteBool, WordBool
      or LongBool value is combined and compared by its truth, also with a Boolean. As
      integers, the WordBools 256 and 1 (both True) gave False for and and for =, and True for xor. A
      comparison with a False constant is left to the integer operation, which gives the same answer and keeps
      the truth test (`x <> 0`) from coming back here; and, or and xor with one combine the truths, a Boolean }
    lBool1 := _BoolType(BVal.FVal1);
    lBool2 := _BoolType(BVal.FVal2);
    if (lBool1 <> nil) and (lBool2 <> nil) and ((lBool1 <> FDefaultBoolType) or (lBool2 <> FDefaultBoolType)) and
      (BVal.Operator in [otAnd, otOr, otXor, otEqual, otNotEqual]) and
      not ((BVal.Operator in [otEqual, otNotEqual]) and (_IsZeroData(BVal.FVal1) or _IsZeroData(BVal.FVal2))) and
      not _IsUnwrappedReplace(BVal.FVal1) and not _IsUnwrappedReplace(BVal.FVal2) then
    begin
      lA := _BoolTruth(BVal.FVal1, lBool1);
      lB := _BoolTruth(BVal.FVal2, lBool2);
      lOp := TPSBinValueOp.Create;
      lOp.Pos := BVal.Pos;
      lOp.Row := BVal.Row;
      lOp.Col := BVal.Col;
      lOp.Operator := BVal.Operator;
      lOp.aType := at2ut(FDefaultBoolType);
      lOp.Val1 := lA;
      lOp.Val2 := lB;
      try
        Result := WriteCalculation(lOp, Output);
      finally
        lA.Val1 := nil;
        lB.Val1 := nil;
        lOp.Free;
      end;
      exit;
    end;
    if (BVal.Operator >= otGreaterEqual) or (BVal.Operator = otAs) then
    begin
      if BVal.FVal1.ClassType = TPSValueNil then
      begin
        tmpp := AllocStackReg(GetTypeNo(BlockInfo, BVal.FVal2));
        if not MakeNil(BVal.FVal1.Pos, BVal.FVal1.Row, BVal.FVal1.Col, tmpp) then
        begin
          tmpp.Free;
          Result := False;
          exit;
        end;
        tmpc := TPSValueReplace.Create;
        with TPSValueReplace(tmpc) do
        begin
          OldValue := BVal.FVal1;
          NewValue := tmpp;
        end;
        BVal.FVal1 := tmpc;
      end;
      if BVal.FVal2.ClassType = TPSValueNil then
      begin
        tmpp := AllocStackReg(GetTypeNo(BlockInfo, BVal.FVal1));
        if not MakeNil(BVal.FVal2.Pos, BVal.FVal2.Row, BVal.FVal2.Col, tmpp) then
        begin
          tmpp.Free;
          Result := False;
          exit;
        end;
        tmpc := TPSValueReplace.Create;
        with TPSValueReplace(tmpc) do
        begin
          OldValue := BVal.FVal2;
          NewValue := tmpp;
        end;
        BVal.FVal2 := tmpc;
      end;
      if GetTypeNo(BlockInfo, BVal.FVal1).BaseType = btExtClass then
      begin
        if not TPSUndefinedClassType(GetTypeNo(BlockInfo, BVal.FVal1)).ExtClass.CompareClass(GetTypeNo(BlockInfo, Bval.FVal2), ProcNo) then
        begin
          MakeError('', ecTypeMismatch, '');
          Result := False;
          exit;
        end;
        tmpp := TPSValueProcNo.Create;
        TPSValueProcNo(tmpp).ProcNo := ProcNo;
        with TPSValueProcNo(tmpp) do
        begin
          ResultType := at2ut(FDefaultBoolType);
          Parameters := TPSParameters.Create;
          Pos := BVal.Pos;
          Col := BVal.Col;
          Row := BVal.Row;
          with parameters.Add do
          begin
            Val := BVal.FVal1;
            ExpectedType := GetTypeNo(BlockInfo, Val);
          end;
          with parameters.Add do
          begin
            Val := BVal.FVal2;
            ExpectedType := GetTypeNo(BlockInfo, Val);
          end;
        end;
        if Bval.Operator = otNotEqual then
        begin
          tmpc := TPSUnValueOp.Create;
          TPSUnValueOp(tmpc).Operator := otNot;
          TPSUnValueOp(tmpc).Val1 := tmpp;
          TPSUnValueOp(tmpc).aType := GetTypeNo(BlockInfo, tmpp);
        end else tmpc := tmpp;
        Result := WriteCalculation(tmpc, Output);
        with TPSValueProcNo(tmpp) do
        begin
          Parameters[0].Val := nil;
          Parameters[1].Val := nil;
        end;
        tmpc.Free;
        if BVal.Val1.ClassType = TPSValueReplace then
        begin
          tmpp := TPSValueReplace(BVal.Val1).OldValue;
          BVal.Val1.Free;
          BVal.Val1 := tmpp;
        end;
        if BVal.Val2.ClassType = TPSValueReplace then
        begin
          tmpp := TPSValueReplace(BVal.Val2).OldValue;
          BVal.Val2.Free;
          BVal.Val2 := tmpp;
        end;
        exit;
      end;
      { each preparation that succeeded is undone, and a nil operand's replacement unwrapped, whatever the
        outcome: an exit that skipped them left a computed index's replacement, the operand it replaced or the
        nil unfreed }
      lPrep1 := False;
      lPrep2 := False;
      lPrepOut := PreWriteOutRec(Output, nil);
      if lPrepOut then
        lPrep1 := PreWriteOutRec(BVal.FVal1, GetTypeNo(BlockInfo, BVal.FVal2));
      if lPrep1 then
        lPrep2 := PreWriteOutRec(BVal.FVal2, GetTypeNo(BlockInfo, BVal.FVal1));
      Result := lPrep2;
      if Result and (BVal.Operator = otAs) then
      begin
        { the object is copied into a temporary and its class checked there (CM_CA 10 raises on a mismatch and
          writes nothing; CM_CO, the check `is` makes, would write a Boolean), and only then copied into
          Output: a cast that fails leaves its destination as it was, as in Delphi }
        tmpp := AllocStackReg(BVal.aType);
        BlockWriteByte(BlockInfo, CM_A);
        Result := WriteOutRec(tmpp, False) and writeOutRec(BVal.FVal1, True);
        if Result then
        begin
          BlockWriteByte(BlockInfo, Cm_CA);
          BlockWriteByte(BlockInfo, 10);
          Result := WriteOutRec(tmpp, False) and writeOutRec(BVal.FVal2, True);
        end;
        if Result then
        begin
          BlockWriteByte(BlockInfo, CM_A);
          Result := WriteOutRec(Output, False) and WriteOutRec(tmpp, True);
        end;
        tmpp.Free;
      end else if Result then
      begin
        BlockWriteByte(BlockInfo, CM_CO);
        case BVal.Operator of
          otGreaterEqual: BlockWriteByte(BlockInfo, 0);
          otLessEqual: BlockWriteByte(BlockInfo, 1);
          otGreater: BlockWriteByte(BlockInfo, 2);
          otLess: BlockWriteByte(BlockInfo, 3);
          otEqual: BlockWriteByte(BlockInfo, 5);
          otNotEqual: BlockWriteByte(BlockInfo, 4);
          otIn: BlockWriteByte(BlockInfo, 6);
          otIs: BlockWriteByte(BlockInfo, 7);
        end;

        Result := WriteOutRec(Output, False) and writeOutRec(BVal.FVal1, True) and writeOutRec(BVal.FVal2, True);
      end;
      // Skip AfterWriteOutRec/unwrap when ValuesAllocatedBeforeOutput - see CheckFurther
      // Instead let the owner (TPSBinValueOp) handle cleanup when it's destroyed. This happens when
      // vin.Free is called before vout.Free in the caller (e.g., ProcessIf).
      if lPrep1 and ((BVal.Val1.ClassType <> TPSValueReplace) or
        not TPSValueReplace(BVal.Val1).ValuesAllocatedBeforeOutput) then
        AfterWriteOutRec(BVal.FVal1);
      if lPrep2 and ((BVal.Val2.ClassType <> TPSValueReplace) or
        not TPSValueReplace(BVal.Val2).ValuesAllocatedBeforeOutput) then
        AfterWriteOutRec(BVal.FVal2);
      if lPrepOut then
        AfterWriteOutrec(Output);
      if (BVal.Val1.ClassType = TPSValueReplace) and not TPSValueReplace(BVal.Val1).ValuesAllocatedBeforeOutput then
      begin
        tmpp := TPSValueReplace(BVal.Val1).OldValue;
        BVal.Val1.Free;
        BVal.Val1 := tmpp;
      end;
      if (BVal.Val2.ClassType = TPSValueReplace) and not TPSValueReplace(BVal.Val2).ValuesAllocatedBeforeOutput then
      begin
        tmpp := TPSValueReplace(BVal.Val2).OldValue;
        BVal.Val2.Free;
        BVal.Val2 := tmpp;
      end;
      if not Result then
        exit;
    end else begin
      if (BVal.aType <> nil) and (BVal.aType <> GetTypeNo(BlockInfo, Output)) then begin
        tmpp := AllocStackReg(BVal.aType);
        { an operation that fails to compile stops the expression: its temporary was never written }
        if not PreWriteOutrec(tmpp, nil) then
        begin
          tmpp.Free;
          Result := False;
          exit;
        end;
        result := DoBinCalc(BVal, tmpp);
        afterwriteoutrec(tmpp);
        if result then
          result := WriteCalculation(tmpp, output);
        tmpp.Free;
        exit;
      end;

      if not PreWriteOutRec(Output, nil) then
      begin
        Result := False;
        exit;
      end;
      if not SameReg(Output, BVal.Val1) then
      begin
        if not WriteCalculation(BVal.FVal1, Output) then
        begin
          AfterWriteOutRec(Output);
          Result := False;
          exit;
        end;
      end;
      if (FBooleanShortCircuit) and (IsBoolean(BVal.aType)) then
      begin
        if BVal.Operator = otAnd then
        begin
          BlockWriteByte(BlockInfo, Cm_CNG);
          jover := Length(BlockInfo.Proc.FData);
          BlockWriteLong(BlockInfo, 0);
          WriteOutRec(Output, True);
          jend := Length(BlockInfo.Proc.FData);
        end else if BVal.Operator = otOr then
        begin
          BlockWriteByte(BlockInfo, Cm_CG);
          jover := Length(BlockInfo.Proc.FData);
          BlockWriteLong(BlockInfo, 0);
          WriteOutRec(Output, True);
          jend := Length(BlockInfo.Proc.FData);
        end else
        begin
          jover := 0;
          jend := 0;
        end;
      end else
      begin
        jover := 0;
        jend := 0;
      end;
      { a real literal added to a Currency or taken from one is written as a
        Currency when that holds it exactly, as Delphi takes it: added as a
        real, a Double on Win64, it lost the ten-thousandths }
      lCurOp := nil;
      lSavedOp := BVal.FVal2;
      if (BVal.Operator in [otAdd, otSub]) and (BVal.aType <> nil) and (BVal.aType.BaseType = btCurrency) and
        _ExactCurrencyLiteral(BVal.FVal2, lCur) then
      begin
        lCurOp := TPSValueData.Create;
        lCurOp.Pos := BVal.FVal2.Pos;
        lCurOp.Row := BVal.FVal2.Row;
        lCurOp.Col := BVal.FVal2.Col;
        lCurOp.Data := NewVariant(at2ut(BVal.aType));
        lCurOp.Data.tcurrency := lCur;
        BVal.FVal2 := lCurOp;
      end;
      try
        if not PreWriteOutrec(BVal.FVal2, GetTypeNo(BlockInfo, Output)) then
        begin
          AfterWriteOutRec(Output);
          Result := False;
          exit;
        end;
        BlockWriteByte(BlockInfo, Cm_CA);
        { div is / for the runtime, which divides by the operands' types; a
          Variant holds any, and its div has code 11 since bytecode build 24
          (issue #2) }
        if (BVAL.Operator = otIntDiv) and not (GetTypeNo(BlockInfo, Output).BaseType in [btVariant, btNotificationVariant]) then
          BlockWriteByte(BlockInfo, Ord(otDiv))
        else
          BlockWriteByte(BlockInfo, Ord(BVal.Operator));
        if not (WriteOutRec(Output, False) and WriteOutRec(BVal.FVal2, True)) then
        begin
          AfterWriteOutRec(BVal.FVal2);
          AfterWriteOutRec(Output);
          Result := False;
          exit;
        end;
        AfterWriteOutRec(BVal.FVal2);
      finally
        if lCurOp <> nil then
        begin
          BVal.FVal2 := lSavedOp;
          lCurOp.Free;
        end;
      end;
      if FBooleanShortCircuit and (IsBoolean(BVal.aType)) and (JOver <> JEnd) then
        {$ifdef FPC_REQUIRES_PROPER_ALIGNMENT}unaligned{$else}Cardinal{$endif}(Cardinal((@BlockInfo.Proc.FData[jover+1])^)) := Cardinal(Length(BlockInfo.Proc.FData)) - jend;
      AfterWriteOutRec(Output);
    end;
    Result := True;
  end;

  { DoUnCalc's work, its destination prepared: DoUnCalc (below) releases it }
  function _DoUnCalcPrepared(Val: TPSUnValueOp; Output: TPSValue): Boolean;
  var
    Tmp: TPSValue;
    lWide, lSrc: TPSType;
    lTruth: TPSBinValueOp;
    lInner: TPSUnValueOp;
  begin
    { the minus of an Integer, Int64 or UInt64 stays one, as in Delphi, whatever it goes into: computed in a wider
      destination the least Integer's was 2147483648 }
    if (Val.Operator = otMinus) and (GetTypeNo(BlockInfo, Val.FVal1) <> nil) and
      (GetTypeNo(BlockInfo, Val.FVal1).BaseType in [btS32{$IFNDEF PS_NOINT64}, btS64{$ENDIF}{$IFNDEF PS_NOUINT64}, btU64{$ENDIF}]) and
      (GetTypeNo(BlockInfo, Output) <> nil) and
      (GetTypeNo(BlockInfo, Output).BaseType <> GetTypeNo(BlockInfo, Val.FVal1).BaseType) then
    begin
      Tmp := AllocStackReg(GetTypeNo(BlockInfo, Val.FVal1));
      try
        Result := _DoUnCalcPrepared(Val, Tmp) and WriteCalculation(Tmp, Output);
      finally
        Tmp.Free;
      end;
      exit;
    end;
    { a Variant's minus or not is the Variant's own, converted afterwards, as in
      Delphi: computed in a destination of another type it converted the
      Variant first, and `s := -v` negated the text }
    if (Val.Operator in [otMinus, otNot]) and (GetTypeNo(BlockInfo, Val.FVal1) <> nil) and
      (GetTypeNo(BlockInfo, Val.FVal1).BaseType = btVariant) and (GetTypeNo(BlockInfo, Output) <> nil) and
      (GetTypeNo(BlockInfo, Output).BaseType <> btVariant) then
    begin
      Tmp := AllocStackReg(GetTypeNo(BlockInfo, Val.FVal1));
      try
        Result := WriteCalculation(Val.FVal1, Tmp);
        if Result then
        begin
          if Val.Operator = otMinus then
            BlockWriteByte(BlockInfo, cm_vm)
          else
            BlockWriteByte(BlockInfo, cm_in);
          Result := WriteOutRec(Tmp, True) and WriteCalculation(Tmp, Output);
        end;
      finally
        Tmp.Free;
      end;
      exit;
    end;
    case Val.Operator of
      otNot:
        begin
          { an integer not is computed in its operand's type, as in Delphi -- `i := not b` of a Byte 0 is 255:
            written into a destination of another type it took that type's width (-1) }
          if not IsBoolean(GetTypeNo(BlockInfo, Val)) and (Val.aType <> nil) and IsIntType(Val.aType.BaseType) and
            ((GetTypeNo(BlockInfo, Output) = nil) or (GetTypeNo(BlockInfo, Output).BaseType <> Val.aType.BaseType)) then
          begin
            Tmp := AllocStackReg(Val.aType);
            try
              Result := WriteCalculation(Val.FVal1, Tmp);
              if Result then
              begin
                BlockWriteByte(BlockInfo, cm_in);
                Result := WriteOutRec(Tmp, True) and WriteCalculation(Tmp, Output);
              end;
            finally
              Tmp.Free;
            end;
            exit;
          end;
          if not SameReg(Val.FVal1, Output) then
          begin
            if not WriteCalculation(Val.FVal1, Output) then
            begin
              Result := False;
              exit;
            end;
          end;
          if IsBoolean(GetTypeNo(BlockInfo, Val)) then
            BlockWriteByte(BlockInfo, cm_bn)
          else
            BlockWriteByte(BlockInfo, cm_in);
          if not WriteOutRec(Output, True) then
          begin
            Result := False;
            exit;
          end;
        end;
      otMinus:
        begin
          if not SameReg(Val.FVal1, Output) then
          begin
            if not WriteCalculation(Val.FVal1, Output) then
            begin
              Result := False;
              exit;
            end;
          end;
          BlockWriteByte(BlockInfo, cm_vm);
          if not WriteOutRec(Output, True) then
          begin
            Result := False;
            exit;
          end;
        end;
      otCast:
        begin
          { Pointer(s): through the P-char of the text's kind, which holds the address of its characters }
          lSrc := GetTypeNo(BlockInfo, Val.FVal1);
          if IsScriptPointer(Val.aType) and (lSrc <> nil) and (lSrc.BaseType in [btString, btAnsiString
            {$IFNDEF PS_NOWIDESTRING}, btUnicodeString, btWideString{$ENDIF}]) then
          begin
            lInner := TPSUnValueOp.Create;
            lInner.Pos := Val.FVal1.Pos;
            lInner.Row := Val.FVal1.Row;
            lInner.Col := Val.FVal1.Col;
            lInner.Operator := otCast;
            case lSrc.BaseType of
              btAnsiString: lInner.aType := AT2UT(FindType('PANSICHAR'));
              {$IFNDEF PS_NOWIDESTRING}
              btUnicodeString, btWideString: lInner.aType := AT2UT(FindType('PWIDECHAR'));
              {$ENDIF}
            else
              lInner.aType := AT2UT(FindType('PCHAR'));
            end;
            lInner.Val1 := Val.FVal1;
            Val.FVal1 := lInner;
          end;
          { a ByteBool, WordBool or LongBool value cast to another Boolean type is its truth, as in Delphi: the
            assignment below copied it by size, so Boolean(wb) of the WordBool 256 was False }
          lWide := _WideBoolType(Val.FVal1);
          if (lWide <> nil) and (Val.aType <> nil) and IsBoolean(GetTypeCopyLink(Val.aType)) and
            (GetTypeCopyLink(Val.aType) <> lWide) then
          begin
            Tmp := AllocStackReg(at2ut(FDefaultBoolType));
            lTruth := _BoolTruth(Val.FVal1, lWide);
            try
              Result := WriteCalculation(lTruth, Tmp) and WriteCalculation(Tmp, Output);
            finally
              lTruth.Val1 := nil;
              lTruth.Free;
              Tmp.Free;
            end;
            exit;
          end;
          { a character cast always goes through a temporary of its own type: the destination may be
            of another type, an AnsiString for one, which the cast's source cannot be assigned to }
          if (Val.aType.BaseType = btChar) {$IFNDEF PS_NOWIDESTRING}or
            (Val.aType.BaseType = btWideChar){$ENDIF} or
            { so does any cast whose destination is of another kind: the cast's own type decides the value, as
              in Delphi -- `i := Byte(x)` narrows, `v := Integer(w)` converts }
            (GetTypeNo(BlockInfo, Output) = nil) or (GetTypeNo(BlockInfo, Output).BaseType <> Val.aType.BaseType) or
            { an enumeration -- every Boolean type is one -- of another type than the destination's: `w :=
              Boolean(n)` into a WordBool took n whole }
            ((Val.aType.BaseType = btEnum) and
            (GetTypeCopyLink(GetTypeNo(BlockInfo, Output)) <> GetTypeCopyLink(Val.aType))) then
          begin
            Tmp := AllocStackReg(Val.aType);
          end else
            Tmp := Output;
          if not (PreWriteOutRec(Val.FVal1, GetTypeNo(BlockInfo, Tmp)) and PreWriteOutRec(Tmp, GetTypeNo(BlockInfo, Tmp))) then
          begin
            Result := False;
            if tmp <> Output then Tmp.Free;
            exit;
          end;
          BlockWriteByte(BlockInfo, CM_A);
          if not (WriteOutRec(Tmp, False) and WriteOutRec(Val.FVal1, True)) then
          begin
            AfterWriteOutRec(Val.FVal1);
            AfterWriteOutRec(Tmp);
            Result := false;
            if tmp <> Output then Tmp.Free;
            exit;
          end;
          AfterWriteOutRec(val.Fval1);
          if Tmp <> Output then
          begin
            if not WriteCalculation(Tmp, Output) then
            begin
              Result := false;
              Tmp.Free;
              exit;
            end;
          end;
          AfterWriteOutRec(Tmp);
          if Tmp <> Output then
            Tmp.Free;
        end;
      {else donothing}
    end;
    Result := True;
  end;

  { Val into Output: the destination is prepared here and released on every way out, the failing ones too --
    an exit that skipped the release left a computed index's replacement unfreed }
  function DoUnCalc(Val: TPSUnValueOp; Output: TPSValue): Boolean;
  begin
    if not PreWriteOutRec(Output, nil) then
    begin
      Result := False;
      exit;
    end;
    try
      Result := _DoUnCalcPrepared(Val, Output);
    finally
      AfterWriteOutRec(Output);
    end;
  end;


  function GetAddress(Val: TPSValue): Cardinal;
  begin
    if Val.ClassType = TPSValueGlobalVar then
      Result := TPSValueGlobalVar(val).GlobalVarNo
    else if Val.ClassType = TPSValueLocalVar then
      Result := PSAddrStackStart + TPSValueLocalVar(val).LocalVarNo + 1
    else if Val.ClassType = TPSValueParamVar then
      Result := PSAddrStackStart - TPSValueParamVar(val).ParamNo -1
    else if Val.ClassType =  TPSValueAllocatedStackVar then
      Result := PSAddrStackStart + TPSValueAllocatedStackVar(val).LocalVarNo + 1
    else
      Result := InvalidVal;
  end;


  function PreWriteOutRec(var X: TPSValue; FArrType: TPSType): Boolean;
  var
    rr: TPSSubItem;
    tmpp,
      tmpc: TPSValue;
    i: Longint;
    lElemType: TPSType;
    function MakeSet(SetType: TPSSetType; arr: TPSValueArray): Boolean;
    var
      c, i: Longint;
      dataval: TPSValueData;
      mType: TPSType;
    begin
      Result := True;
      dataval := TPSValueData.Create;
      dataval.Data := NewVariant(FarrType);
      for i := 0 to arr.count -1 do
      begin
        mType := GetTypeNo(BlockInfo, arr.Item[i]);
        if (mType = nil) or ((mType <> SetType.SetType) and
           not (IsIntType(mType.FBaseType) and IsIntType(SetType.SetType.BaseType)) and
           not (IsCharType(mType.FBaseType) and IsCharType(SetType.SetType.BaseType))) then
        begin
          with MakeError('', ecTypeMismatch, '') do
          begin
            FCol := arr.item[i].Col;
            FRow := arr.item[i].Row;
            FPosition := arr.item[i].Pos;
          end;
          DataVal.Free;
          Result := False;
          exit;
        end;
        if arr.Item[i] is TPSValueData then
        begin
          c := GetInt(TPSValueData(arr.Item[i]).Data, Result);
          if not Result then
          begin
            dataval.Free;
            exit;
          end;
          if (c < 0) or (c >= SetType.BitSize) then
          begin
            with MakeError('', ecTypeMismatch, '') do
            begin
              FCol := arr.item[i].Col;
              FRow := arr.item[i].Row;
              FPosition := arr.item[i].Pos;
            end;
            DataVal.Free;
            Result := False;
            exit;
          end;
          Set_MakeMember(c, dataval.Data.tstring);
        end else
        begin
          DataVal.Free;
          MakeError('', ecTypeMismatch, '');
          Result := False;
          exit;
        end;
      end;
      tmpc := TPSValueReplace.Create;
      with TPSValueReplace(tmpc) do
      begin
        OldValue := x;
        NewValue := dataval;
        PreWriteAllocated := True;
      end;
      x := tmpc;
    end;
  begin
    Result := True;
    if x.ClassType = TPSValueReplace then
    begin
      if TPSValueReplace(x).PreWriteAllocated then
      begin
        inc(TPSValueReplace(x).FReplaceTimes);
      end;
    end else
    if (x.ClassType = TPSValueData) and (TPSValueData(x).Data.FType.BaseType in [btRecord, btStaticArray, btArray,
      btClass, btPointer, btVariant{$IFNDEF PS_NOINTERFACES}, btInterface{$ENDIF}]) then
    begin
      { a host's constant of a type no constant in the bytecode holds: the value
        it was given, which is none, as a fresh variable -- zero, nil, Unassigned }
      tmpp := AllocStackReg(TPSValueData(x).Data.FType);
      tmpc := TPSValueReplace.Create;
      with TPSValueReplace(tmpc) do
      begin
        PreWriteAllocated := True;
        OldValue := x;
        NewValue := tmpp;
      end;
      x := tmpc;
    end else
    if x.ClassType = TPSValueProcPtr then
    begin
      if FArrType = nil then
      begin
        MakeError('', ecTypeMismatch, '');
        Result := False;
        Exit;
      end;
      tmpp := TPSValueData.Create;
      TPSValueData(tmpp).Data := NewVariant(FArrType);
      TPSValueData(tmpp).Data.tu32 := TPSValueProcPtr(x).ProcPtr;
      tmpc := TPSValueReplace.Create;
      with TPSValueReplace(tmpc) do
      begin
        PreWriteAllocated := True;
        OldValue := x;
        NewValue := tmpp;
      end;
      x := tmpc;
    end else
    if x.ClassType = TPSValueNil then
    begin
      if FArrType = nil then
      begin
        MakeError('', ecTypeMismatch, '');
        Result := False;
        Exit;
      end;
      tmpp := AllocStackReg(FArrType);
      if not MakeNil(x.Pos, x.Row, x.Col, tmpp) then
      begin
        tmpp.Free;
        Result := False;
        exit;
      end;
      tmpc := TPSValueReplace.Create;
      with TPSValueReplace(tmpc) do
      begin
        PreWriteAllocated := True;
        OldValue := x;
        NewValue := tmpp;
      end;
      x := tmpc;
    end else
    if x.ClassType = TPSValueArray then
    begin
      if FArrType = nil then
      begin
        MakeError('', ecTypeMismatch, '');
        Result := False;
        Exit;
      end;
      if TPSType(FArrType).BaseType = btSet then
      begin
        Result := MakeSet(TPSSetType(FArrType), TPSValueArray(x));
        exit;
      end;
      { an array constructor makes a dynamic array, which the run time cannot
        copy into a static array: refused, as Delphi refuses it }
      if TPSType(FArrType).BaseType = btStaticArray then
      begin
        MakeError('', ecTypeMismatch, '');
        Result := False;
        Exit;
      end;
      if TPSType(FarrType).BaseType = btVariant then
        FArrType := at2ut(FindAndAddType(self, '!OPENARRAYOFVARIANT', 'array of Variant'));
      if TPSType(FarrType).BaseType <> btArray then 
        FArrType := at2ut(FindAndAddType(self, '!OPENARRAYOFVARIANT', 'array of Variant'));

      tmpp := AllocStackReg(FArrType);
      tmpc := AllocStackReg(FindBaseType(bts32));
      BlockWriteByte(BlockInfo, CM_A);
      WriteOutrec(tmpc, False);
      BlockWriteByte(BlockInfo, 1);
      BlockWriteLong(BlockInfo, FindBaseType(bts32).FinalTypeNo);
      BlockWriteLong(BlockInfo, TPSValueArray(x).Count);
      BlockWriteByte(BlockInfo, CM_PV);
      WriteOutrec(tmpp, False);
      BlockWriteByte(BlockInfo, CM_C);
      BlockWriteLong(BlockInfo, FindSystemProc('SetArrayLength'));
      BlockWriteByte(BlockInfo, CM_PO);
      tmpc.Free;
      rr := TPSSubNumber.Create;
      rr.aType := TPSArrayType(FArrType).ArrayTypeNo;
      TPSValueVar(tmpp).RecAdd(rr);
      for i := 0 to TPSValueArray(x).Count -1 do
      begin
        TPSSubNumber(rr).SubNo := i;
        tmpc := TPSValueArray(x).Item[i];
        { an element of an array of a class must be an object of that class, as in Delphi: the array goes to
          native code that uses each element as the class, and a number or a Variant would be taken as the
          object's address; an element of an array of an interface must be an interface that is that one --
          one interface is copied to another without a query for it -- or an object, which is queried }
        if ((TPSArrayType(FArrType).ArrayTypeNo.BaseType = btClass) and ((GetTypeNo(BlockInfo, tmpc) = nil) or
          (GetTypeNo(BlockInfo, tmpc).BaseType <> btClass) or
          not IsCompatibleType(TPSArrayType(FArrType).ArrayTypeNo, GetTypeNo(BlockInfo, tmpc), False))){$IFNDEF PS_NOINTERFACES} or
          ((TPSArrayType(FArrType).ArrayTypeNo.BaseType = btInterface) and ((GetTypeNo(BlockInfo, tmpc) = nil) or
          not (GetTypeNo(BlockInfo, tmpc).BaseType in [btInterface, btClass]) or
          not IsCompatibleType(TPSArrayType(FArrType).ArrayTypeNo, GetTypeNo(BlockInfo, tmpc), False))){$ENDIF} then
        begin
          MakeError('', ecTypeMismatch, '');
          tmpp.Free;
          Result := false;
          exit;
        end;
        { an element is checked as an assignment to the element is, as in Delphi: `[256]` for an array of
          Boolean was copied by size (False), and an enumeration entered an array of Integer. An array of
          Variant (an array of const) and an array of Pointer take what they took }
        if not (TPSArrayType(FArrType).ArrayTypeNo.BaseType in [btVariant, btPointer]) and
          not CheckCompatType(tmpp, tmpc) then
        begin
          MakeError('', ecTypeMismatch, '');
          tmpp.Free;
          Result := false;
          exit;
        end;
        { a ByteBool, WordBool or LongBool element of an array of another Boolean type goes in by its truth, as
          an assignment writes it: copied by size, the WordBool 256 became the Boolean 0 }
        if (_WideBoolType(tmpc) <> nil) and IsBoolean(GetTypeCopyLink(TPSArrayType(FArrType).ArrayTypeNo)) and
          (GetTypeCopyLink(TPSArrayType(FArrType).ArrayTypeNo) <> _WideBoolType(tmpc)) then
        begin
          if not WriteCalculation(tmpc, tmpp) then
          begin
            tmpp.Free;
            Result := false;
            exit;
          end;
          Continue;
        end;
        { a constant element of an array of Single, Double or Currency goes in as an assignment writes it:
          converted when the script compiles, refused past Currency's range }
        if (tmpc.ClassType = TPSValueData) and
          (GetTypeCopyLink(TPSArrayType(FArrType).ArrayTypeNo).BaseType in [btSingle, btDouble, btCurrency]) then
        begin
          if not WriteCalculation(tmpc, tmpp) then
          begin
            tmpp.Free;
            Result := false;
            exit;
          end;
          Continue;
        end;
        { a set or array constructor takes the element's own type, as in Delphi:
          an array of Variant does not convert into a set or an array element.
          A static array element refuses it (above) }
        if (TPSArrayType(FArrType).ArrayTypeNo.BaseType in [btSet, btArray, btStaticArray]) and
          (tmpc is TPSValueArray) then
          lElemType := TPSArrayType(FArrType).ArrayTypeNo
        else
          lElemType := GetTypeNo(BlockInfo, tmpc);
        { an element of no type -- a call of a routine with no result, an operator on
          one -- has no value to put in, and an array of Variant or of Pointer passed
          the checks above whatever the element }
        if lElemType = nil then
        begin
          MakeError('', ecTypeMismatch, '');
          tmpp.Free;
          Result := false;
          exit;
        end;
        if not PreWriteOutRec(tmpc, lElemType) then
        begin
          tmpp.Free;
          Result := false;
          exit;
        end;
        if TPSArrayType(FArrType).ArrayTypeNo.BaseType = btPointer then
          BlockWriteByte(BlockInfo, cm_spc)
        else
          BlockWriteByte(BlockInfo, cm_a);
        if not (WriteOutrec(tmpp, False) and WriteOutRec(tmpc, True)) then
        begin
          Tmpp.Free;
          Result := false;
          exit;
        end;
        AfterWriteOutRec(tmpc);
      end;
      TPSValueVar(tmpp).RecDelete(0);
      tmpc := TPSValueReplace.Create;
      with TPSValueReplace(tmpc) do
      begin
        PreWriteAllocated := True;
        OldValue := x;
        NewValue := tmpp;
      end;
      x := tmpc;
    end else if (x.ClassType = TPSUnValueOp) then
    begin
      tmpp := AllocStackReg(GetTypeNo(BlockInfo, x));
      if not DoUnCalc(TPSUnValueOp(x), tmpp) then
      begin
        tmpp.Free;
        Result := False;
        exit;
      end;
      tmpc := TPSValueReplace.Create;
      with TPSValueReplace(tmpc) do
      begin
        PreWriteAllocated := True;
        OldValue := x;
        NewValue := tmpp;
      end;
      x := tmpc;
    end else if (x.ClassType = TPSBinValueOp) then
    begin
      tmpp := AllocStackReg(GetTypeNo(BlockInfo, x));
      if not DoBinCalc(TPSBinValueOp(x), tmpp) then
      begin
        tmpp.Free;
        Result := False;
        exit;
      end;
      tmpc := TPSValueReplace.Create;
      with TPSValueReplace(tmpc) do
      begin
        PreWriteAllocated := True;
        OldValue := x;
        NewValue := tmpp;
      end;
      x := tmpc;
    end else if x is TPSValueProc then
    begin
      tmpp := AllocStackReg(TPSValueProc(x).ResultType);
      if not WriteCalculation(x, tmpp) then
      begin
        tmpp.Free;
        Result := False;
        exit;
      end;
      tmpc := TPSValueReplace.Create;
      with TPSValueReplace(tmpc) do
      begin
        PreWriteAllocated := True;
        OldValue := x;
        NewValue := tmpp;
      end;
      x := tmpc;
    end else if (x is TPSValueVar) and (TPSValueVar(x).RecCount <> 0) then
    begin
      if  TPSValueVar(x).RecCount = 1 then
      begin
        rr := TPSValueVar(x).RecItem[0];
        if rr.ClassType <> TPSSubValue then
          exit; // there is no need pre-calculate anything
        if (TPSSubValue(rr).SubNo is TPSValueVar) and (TPSValueVar(TPSSubValue(rr).SubNo).RecCount = 0) then
          exit;
      end; //if
      tmpp := AllocPointer(GetTypeNo(BlockInfo, x));
      BlockWriteByte(BlockInfo, cm_sp);
      WriteOutRec(tmpp, True);
      BlockWriteByte(BlockInfo, 0);
      BlockWriteLong(BlockInfo, GetAddress(x));
      for i := 0 to TPSValueVar(x).RecCount - 1 do
      begin
        rr := TPSValueVar(x).RecItem[I];
        if rr.ClassType = TPSSubNumber then
        begin
          BlockWriteByte(BlockInfo, cm_sp);
          WriteOutRec(tmpp, false);
          BlockWriteByte(BlockInfo, 2);
          BlockWriteLong(BlockInfo, GetAddress(tmpp));
          BlockWriteLong(BlockInfo, TPSSubNumber(rr).SubNo);
        end else begin // if rr.classtype = TPSSubValue then begin
          { a 64-bit index keeps its width, so that the run time checks the value the script computed: a
            Cardinal temporary dropped the high half before the bounds check }
          {$IFNDEF PS_NOINT64}
          if (GetTypeNo(BlockInfo, TPSSubValue(rr).SubNo) <> nil) and
            ((GetTypeNo(BlockInfo, TPSSubValue(rr).SubNo).BaseType = btS64) or
            (GetTypeNo(BlockInfo, TPSSubValue(rr).SubNo).BaseType = btU64)) then
            tmpc := AllocStackReg(GetTypeNo(BlockInfo, TPSSubValue(rr).SubNo))
          else
          {$ENDIF}
            tmpc := AllocStackReg(FindBaseType(btU32));
          if not WriteCalculation(TPSSubValue(rr).SubNo, tmpc) then
          begin
            tmpc.Free;
            tmpp.Free;
            Result := False;
            exit;
          end; //if
          BlockWriteByte(BlockInfo, cm_sp);
          WriteOutRec(tmpp, false);
          BlockWriteByte(BlockInfo, 3);
          BlockWriteLong(BlockInfo, GetAddress(tmpp));
          BlockWriteLong(BlockInfo, GetAddress(tmpc));
          tmpc.Free;
        end;
      end; // for
      tmpc := TPSValueReplace.Create;
      with TPSValueReplace(tmpc) do
      begin
        OldValue := x;
        NewValue := tmpp;
        PreWriteAllocated := True;
      end;
      x := tmpc;
    end;

  end;

  procedure AfterWriteOutRec(var x: TPSValue);
  var
    tmp: TPSValue;
  begin
    if (x.ClassType = TPSValueReplace) and (TPSValueReplace(x).PreWriteAllocated) then
    begin
      Dec(TPSValueReplace(x).FReplaceTimes);
      if TPSValueReplace(x).ReplaceTimes = 0 then
      begin
        tmp := TPSValueReplace(x).OldValue;
        x.Free;
        x := tmp;
      end;
    end;
  end; //afterwriteoutrec

  function WriteOutRec(x: TPSValue; AllowData: Boolean): Boolean;
  var
    rr: TPSSubItem;
  begin
    Result := True;
    if x.ClassType = TPSValueReplace then
      Result := WriteOutRec(TPSValueReplace(x).NewValue, AllowData)
    else if x is TPSValueVar then
    begin
      if TPSValueVar(x).RecCount = 0 then
      begin
        BlockWriteByte(BlockInfo, 0);
        BlockWriteLong(BlockInfo, GetAddress(x));
      end
      else
      begin
        rr := TPSValueVar(x).RecItem[0];
        if rr.ClassType = TPSSubNumber then
        begin
          BlockWriteByte(BlockInfo, 2);
          BlockWriteLong(BlockInfo, GetAddress(x));
          BlockWriteLong(BlockInfo, TPSSubNumber(rr).SubNo);
        end
        else
        begin
          BlockWriteByte(BlockInfo, 3);
          BlockWriteLong(BlockInfo, GetAddress(x));
          BlockWriteLong(BlockInfo, GetAddress(TPSSubValue(rr).SubNo));
        end;
      end;
    end else if x.ClassType = TPSValueData then
    begin
      if AllowData then
      begin
        BlockWriteByte(BlockInfo, 1);
        if not BlockWriteVariant(BlockInfo, TPSValueData(x).Data{$IF NOT Defined( PS_NOINT64 ) AND NOT Defined( PS_NOUINT64 )}, FExecIs64Bit{$IFEND}) then
          Result := False;
      end
      else
        Result := False;
    end else
      Result := False;
  end;

  function ReadParameters(IsProperty: Boolean; Dest: TPSParameters): Boolean; forward;
{$IFNDEF PS_NOIDISPATCH}
  function ReadIDispatchParameters(const ProcName: tbtString; aVariantType: TPSVariantType; FSelf: TPSValue): TPSValue; forward;
{$ENDIF}
  function ReadProcParameters(ProcNo: Cardinal; FSelf: TPSValue): TPSValue; forward;
  function ReadVarParameters(ProcNoVar: TPSValue): TPSValue; forward;

  function calc(endOn: TPSPasToken): TPSValue; forward;

  { a member of a type, aName its routine (_TypeMember), the parser at the member: a call, a property, class
    property or class var read through the routine, or, where := follows, written through aName@. aSelf: the
    value a member of a value takes as Self, by reference, through a temporary where it is no variable, as
    Delphi calls a method of a function's result too (_ProcessFunction); nil for a static one. The call owns
    aSelf, a failure frees it }
  function ReadTypeMember(const aName: tbtString; aSelf: TPSValue): TPSValue;
  var
    lState: TPSPascalParserStateData;
    lProcNo: Cardinal;
    lDecl: TPSParametersDecl;
    lVal: TPSValue;
  begin
    Result := nil;
    FParser.StateSave(lState, pslFull);
    FParser.Next;
    if FParser.CurrTokenId = CSTI_Assignment then
    begin
      if not _IsRegisteredName(Self, aName + '@') then
      begin
        aSelf.Free;
        FParser.StateRestore(lState);
        MakeError('', ecReadOnlyProperty, '');
        Exit;
      end;
      lProcNo := FindProc(aName + '@');
      lDecl := TPSExternalProcedure(FProcs[lProcNo]).RegProc.Decl;
      FParser.Next;
      lVal := Calc(CSTI_SemiColon);
      if lVal = nil then
      begin
        aSelf.Free;
        Exit;
      end;
      UseProc(lDecl);
      Result := TPSValueProcNo.Create;
      Result.SetParserPos(FParser);
      TPSValueProcNo(Result).ProcNo := lProcNo;
      TPSValueProcNo(Result).ResultType := nil;
      TPSValueProcNo(Result).Parameters := TPSParameters.Create;
      if aSelf <> nil then
        TPSValueProcNo(Result).Parameters.Add;
      TPSValueProcNo(Result).Parameters.Add.Val := lVal;
      if not ValidateParameters(BlockInfo, TPSValueProcNo(Result).Parameters, lDecl) then
      begin
        aSelf.Free;
        Result.Free;
        Result := nil;
        Exit;
      end;
    end else
    begin
      if not _IsRegisteredName(Self, aName) then
      begin
        aSelf.Free;
        FParser.StateRestore(lState);
        MakeError('', ecWriteOnlyProperty, '');
        Exit;
      end;
      { which frees aSelf where it fails }
      Result := ReadProcParameters(FindProc(aName), aSelf);
      if Result = nil then
        Exit;
    end;
    if aSelf <> nil then
      with TPSValueProcNo(Result).Parameters[0] do
      begin
        Val := aSelf;
        ExpectedType := TPSExternalProcedure(FProcs[TPSValueProcNo(Result).ProcNo]).RegProc.SelfType;
        ParamMode := pmInOut;
      end;
  end;

  { x.Name, a member of x's type aType (_TypeMember), the parser at the name: one of a value takes x as Self, x
    goes for a static one; the call is x then. The new value is made before the old one goes, so that a with's
    check tells them apart by their address }
  procedure ReadValueMember(var x: TPSValue; aType: TPSType);
  var
    lName: tbtString;
    lSelfType: TPSType;
    lNew: TPSValue;
  begin
    lName := _TypeMember(Self, _MemberType(Self, x, aType), FParser.GetToken, lSelfType);
    if lSelfType <> nil then
      x := ReadTypeMember(lName, x)
    else
    begin
      lNew := ReadTypeMember(lName, nil);
      x.Free;
      x := lNew;
    end;
  end;

  procedure CheckNotificationVariant(var Val: TPSValue);
  var
    aType: TPSType;
    Call: TPSValueProcNo;
    tmp: TPSValue;
  begin
    if not (Val is TPSValueGlobalVar) then exit;
    aType := GetTypeNo(BlockInfo, Val);
    if (AType = nil) or (AType.BaseType <> btNotificationVariant) then exit;
    if FParser.CurrTokenId = CSTI_Assignment then
    begin
      Call := TPSValueProcNo.Create;
      Call.ResultType := nil;
      Call.SetParserPos(FParser);
      Call.ProcNo := FindProc('!NOTIFICATIONVARIANTSET');;
      Call.SetParserPos(FParser);
      Call.Parameters := TPSParameters.Create;
      Tmp := TPSValueData.Create;
      TPSVAlueData(tmp).Data := NewVariant(at2ut(FindBaseType(btString)));
      tbtString(TPSValueData(tmp).Data.tstring) := TPSVar(FVars[TPSValueGlobalVar(Val).GlobalVarNo]).OrgName;
      with call.Parameters.Add do
      begin
        Val := tmp;
        ExpectedType := TPSValueData(tmp).Data.FType;
      end;
      FParser.Next;
      tmp := Calc(CSTI_SemiColon);
      if tmp = nil then
      begin
        Call.Free;
        Val.Free;
        Val := nil;
        exit;
      end;
      with Call.Parameters.Add do
      begin
        Val := tmp;
        ExpectedType := at2ut(FindBaseType(btVariant));
      end;
      Val.Free;
      Val := Call;
    end else begin
      Call := TPSValueProcNo.Create;
      Call.ResultType := AT2UT(FindBaseType(btVariant));
      Call.SetParserPos(FParser);
      Call.ProcNo := FindProc('!NOTIFICATIONVARIANTGET');
      Call.SetParserPos(FParser);
      Call.Parameters := TPSParameters.Create;
      Tmp := TPSValueData.Create;
      TPSVAlueData(tmp).Data := NewVariant(at2ut(FindBaseType(btString)));
      tbtString(TPSValueData(tmp).Data.tstring) := TPSVar(FVars[TPSValueGlobalVar(Val).GlobalVarNo]).OrgName;
      with call.Parameters.Add do
      begin
        Val := tmp;
        ExpectedType := TPSValueData(tmp).Data.FType;
      end;
      Val.Free;
      Val := Call;
    end;
  end;

    procedure CheckProcCall(var x: TPSValue);
    var
      aType: TPSType;
    begin
      if FParser.CurrTokenId in [CSTI_Dereference, CSTI_OpenRound] then
      begin
        aType := GetTypeNo(BlockInfo, x);
        if (aType = nil) or (aType.BaseType <> btProcPtr) then
        begin
          MakeError('', ecTypeMismatch, '');
          x.Free;
          x := nil;
          Exit;
        end;
        if FParser.CurrTokenId = CSTI_Dereference then
          FParser.Next;
        x := ReadVarParameters(x);
      end;
    end;

    procedure CheckFurther(var x: TPSValue; ImplicitPeriod: Boolean);
    var
      t: Cardinal;
      rr: TPSSubItem;
      L: Longint;
      u: TPSType;
      Param: TPSParameter;
      tmp, tmpn: TPSValue;
      tmp3: TPSValueProcNo;
      tmp2: Boolean;
      tmpTypeNo: TPSType;
      lKeep: TPSValue;
      function FindSubR(const n: tbtString; FType: TPSType): Cardinal;
      var
        h, I: Longint;
        rvv: PIFPSRecordFieldTypeDef;
      begin
        h := MakeHash(n);
        for I := 0 to TPSRecordType(FType).RecValCount - 1 do
        begin
          rvv := TPSRecordType(FType).RecVal(I);
          if (rvv.FieldNameHash = h) and (rvv.FieldName = n) then
          begin
            Result := I;
            exit;
          end;
        end;
        Result := InvalidVal;
      end;

    begin
(*      if not (x is TPSValueVar) then
        Exit;*)
      u := GetTypeNo(BlockInfo, x);
      if u = nil then exit;
      while True do
      begin
        if (u.BaseType = btClass) {$IFNDEF PS_NOINTERFACES}or (u.BaseType = btInterface){$ENDIF}
        {$IFNDEF PS_NOIDISPATCH}or (u.BaseType = btNotificationVariant){$ENDIF} or (u.BaseType = btExtClass) then exit;
        if FParser.CurrTokenId = CSTI_OpenBlock then
        begin
          if (u.BaseType = btString) or (u.BaseType = btAnsiString) {$IFNDEF PS_NOWIDESTRING} or
            (u.BaseType = btWideString) or (u.BaseType = btUnicodeString) {$ENDIF}
            {$IFDEF PS_HAVEVARIANT}or (u.BaseType = btVariant){$ENDIF} then
          begin
             FParser.Next;
            tmp := Calc(CSTI_CloseBlock);
            if tmp = nil then
            begin
              x.Free;
              x := nil;
              exit;
            end;
            if (GetTypeNo(BlockInfo, tmp) = nil) or not IsIntType(GetTypeNo(BlockInfo, tmp).BaseType) then
            begin
              MakeError('', ecTypeMismatch, '');
              tmp.Free;
              x.Free;
              x := nil;
              exit;
            end;
            FParser.Next;
            if FParser.CurrTokenId = CSTI_Assignment then
            begin
              if not (x is TPSValueVar) then begin
                MakeError('', ecVariableExpected, '');
                tmp.Free;
                x.Free;
                x := nil;
                exit;
              end;
              {$IFDEF PS_HAVEVARIANT}if (u.BaseType = btVariant) then
                l := FindSystemProc('VarArraySet') else
              {$ENDIF}
              {$IFNDEF PS_NOWIDESTRING}
              if (u.BaseType = btWideString) or (u.BaseType = btUnicodeString) then
                l := FindSystemProc('WStrSet')
              else
              {$ENDIF}
                l := FindSystemProc('StrSet');
              if l = -1 then
              begin
                MakeError('', ecUnknownIdentifier, 'StrSet');
                tmp.Free;
                x.Free;
                x := nil;
                exit;
              end;
              tmp3 := TPSValueProcNo.Create;
              tmp3.ResultType := nil;
              tmp3.SetParserPos(FParser);
              tmp3.ProcNo := L;
              tmp3.SetParserPos(FParser);
              tmp3.Parameters := TPSParameters.Create;
              param := tmp3.Parameters.Add;
              with tmp3.Parameters.Add do
              begin
                Val := tmp;
                ExpectedType := GetTypeNo(BlockInfo, tmp);
{$IFDEF DEBUG_INT3}
                if not ExpectedType.Used then asm int 3; end;
{$ENDIF DEBUG_INT3}
              end;
              with tmp3.Parameters.Add do
              begin
                Val := x;
                ExpectedType := GetTypeNo(BlockInfo, x);
{$IFDEF DEBUG_INT3}
                if not ExpectedType.Used then asm int 3; end;
{$ENDIF DEBUG_INT3}
                ParamMode := pmInOut;
              end;
              x := tmp3;
              FParser.Next;
              tmp := Calc(CSTI_SemiColon);
              if tmp = nil then
              begin
                x.Free;
                x := nil;
                exit;
              end;
              tmpTypeNo := GetTypeNo(BlockInfo, Tmp);
              {$IFDEF PS_HAVEVARIANT}if (u.BaseType <> btVariant) then {$ENDIF}
              begin
                if (tmpTypeNo = nil) or ((tmpTypeNo.BaseType <> btChar)
                  {$IFNDEF PS_NOWIDESTRING} and (tmpTypeNo.BaseType <> btWideChar) {$ENDIF}) then
                begin
                  x.Free;
                  x := nil;
                  Tmp.Free;
                  MakeError('', ecTypeMismatch, '');
                  exit;

                end;
              end;
              param.Val := tmp;
              {$IFDEF PS_HAVEVARIANT}
              if u.BaseType = btVariant then
                Param.ExpectedType := u else{$ENDIF}
              Param.ExpectedType := tmpTypeNo;
{$IFDEF DEBUG_INT3}
              if not Param.ExpectedType.Used then asm int 3; end;
{$ENDIF DEBUG_INT3}
            end else begin
              {$IFDEF PS_HAVEVARIANT}if (u.BaseType = btVariant) then
                l := FindSystemProc('VarArrayGet') else
              {$ENDIF}
              {$IFNDEF PS_NOWIDESTRING}
              if (u.BaseType = btWideString) or (u.BaseType = btUnicodeString) then
                l := FindSystemProc('WStrGet')
              else
              {$ENDIF}
              l := FindSystemProc('StrGet');
              if l = -1 then
              begin
                MakeError('', ecUnknownIdentifier, 'StrGet');
                tmp.Free;
                x.Free;
                x := nil;
                exit;
              end;
              tmp3 := TPSValueProcNo.Create;
              {$IFDEF PS_HAVEVARIANT}if (u.BaseType = btVariant) then
                tmp3.ResultType := FindBaseType(btVariant) else
              {$ENDIF}
              {$IFNDEF PS_NOWIDESTRING}
              if (u.BaseType = btWideString) or (u.BaseType = btUnicodeString) then
                tmp3.ResultType := FindBaseType(btWideChar)
              else
              {$ENDIF}
              if u.BaseType = btAnsiString then
                tmp3.ResultType := FindBaseType(btAnsiChar)
              else
                tmp3.ResultType := FindBaseType(btChar);
              tmp3.ProcNo := L;
              tmp3.SetParserPos(FParser);
              tmp3.Parameters := TPSParameters.Create;
              with tmp3.Parameters.Add do
              begin
                Val := x;
                ExpectedType := GetTypeNo(BlockInfo, x);
{$IFDEF DEBUG_INT3}
                if not ExpectedType.Used then asm int 3; end;
{$ENDIF DEBUG_INT3}

                if x is TPSValueVar then
                  ParamMode := pmInOut
                else
                  parammode := pmIn;
              end;
              with tmp3.Parameters.Add do
              begin
                Val := tmp;
                ExpectedType := GetTypeNo(BlockInfo, tmp);
{$IFDEF DEBUG_INT3}
                if not ExpectedType.Used then asm int 3; end;
{$ENDIF DEBUG_INT3}
              end;
              x := tmp3;
            end;
            Break;
          end else if ((u.BaseType = btArray) or (u.BaseType = btStaticArray)) and ((x is TPSValueVar) or
            (x is TPSValueProcNo) or (x is TPSValueReplace) or (x.ClassType = TPSValueData)) then
          begin
            { an element of a call's result (F[1], F.v[1]) or of a host's constant: the value in a fresh variable,
              indexed there, the element read as a value, as for a field of one }
            lKeep := nil;
            if not (x is TPSValueVar) then
            begin
              tmp := AllocStackReg(u);
              if (x.ClassType <> TPSValueData) and not WriteCalculation(x, tmp) then
              begin
                tmp.Free;
                x.Free;
                x := nil;
                exit;
              end;
              TPSVar(BlockInfo.Proc.FProcVars[TPSValueAllocatedStackVar(tmp).LocalVarNo]).Use;
              lKeep := x;
              x := tmp;
            end;
            FParser.Next;
            tmp := calc(CSTI_CloseBlock);
            if tmp = nil then
            begin
              x.Free;
              lKeep.Free;
              x := nil;
              exit;
            end;
            tmpTypeNo := GetTypeNo(BlockInfo, tmp);
            if (tmpTypeNo = nil) or (not IsIntType(tmpTypeNo.BaseType) and not (tmpTypeNo.BaseType = btEnum)) then
            begin
              MakeError('', ecTypeMismatch, '');
              tmp.Free;
              x.Free;
              lKeep.Free;
              x := nil;
              exit;
            end;
            if (tmp.ClassType = TPSValueData) then
            begin
              rr := TPSSubNumber.Create;
              TPSValueVar(x).RecAdd(rr);
              { the constant's whole value, less a static array's start: one outside a Cardinal fails the run
                time's bounds check, as a 64-bit variable index does }
              {$IFNDEF PS_NOINT64}
              if (u.BaseType = btStaticArray) then
                TPSSubNumber(rr).SubNo := _ConstIndex(GetInt64(TPSValueData(tmp).Data, tmp2) - TPSStaticArrayType(u).StartOffset)
              else
                TPSSubNumber(rr).SubNo := _ConstIndex(GetInt64(TPSValueData(tmp).Data, tmp2));
              {$ELSE}
              if (u.BaseType = btStaticArray) then
                TPSSubNumber(rr).SubNo := Cardinal(GetInt(TPSValueData(tmp).Data, tmp2) - TPSStaticArrayType(u).StartOffset)
              else
                TPSSubNumber(rr).SubNo := GetUInt(TPSValueData(tmp).Data, tmp2);
              {$ENDIF}
              tmp.Free;
              rr.aType := TPSArrayType(u).ArrayTypeNo;
              u := rr.aType;
            end
            else
            begin
              if (u.BaseType = btStaticArray) then
              begin
                tmpn := TPSBinValueOp.Create;
                TPSBinValueOp(tmpn).Operator := otSub;
                TPSBinValueOp(tmpn).Val1 := tmp;
                tmp := TPSValueData.Create;
                { a 64-bit index keeps its width through the start's subtraction, as the index
                  expression's temporary does }
                {$IFNDEF PS_NOINT64}
                if (GetTypeNo(BlockInfo, TPSBinValueOp(tmpn).Val1).BaseType = btS64) or
                  (GetTypeNo(BlockInfo, TPSBinValueOp(tmpn).Val1).BaseType = btU64) then
                begin
                  TPSValueData(tmp).Data := NewVariant(FindBaseType(btS64));
                  TPSValueData(tmp).Data.ts64 := TPSStaticArrayType(u).StartOffset;
                  TPSBinValueOp(tmpn).Val2 := tmp;
                  TPSBinValueOp(tmpn).aType := FindBaseType(btS64);
                end else
                {$ENDIF}
                begin
                  TPSValueData(tmp).Data := NewVariant(FindBaseType(btS32));
                  TPSValueData(tmp).Data.ts32 := TPSStaticArrayType(u).StartOffset;
                  TPSBinValueOp(tmpn).Val2 := tmp;
                  TPSBinValueOp(tmpn).aType := FindBaseType(btS32);
                end;
                tmp := tmpn;
              end;
              rr := TPSSubValue.Create;
              TPSValueVar(x).recAdd(rr);
              TPSSubValue(rr).SubNo := tmp;
              rr.aType := TPSArrayType(u).ArrayTypeNo;
              u := rr.aType;
            end;
            if FParser.CurrTokenId <> CSTI_CloseBlock then
            begin
              MakeError('', ecCloseBlockExpected, '');
              x.Free;
              lKeep.Free;
              x := nil;
              exit;
            end;
            Fparser.Next;
            if lKeep <> nil then
            begin
              tmpn := TPSValueReplace.Create;
              with TPSValueReplace(tmpn) do
              begin
                FreeOldValue := true;
                FreeNewValue := true;
                OldValue := x;
                NewValue := AllocStackReg(u);
                PreWriteAllocated := true;
                ValuesAllocatedBeforeOutput := true;
              end;
              if not WriteCalculation(x, TPSValueReplace(tmpn).NewValue) then
              begin
                tmpn.Free;
                lKeep.Free;
                x := nil;
                exit;
              end;
              TPSValueReplace(tmpn).Keep := lKeep;
              x := tmpn;
            end;
          end else begin
            MakeError('', ecSemicolonExpected, '');
            x.Free;
            x := nil;
            exit;
          end;
        end
        else if ((FParser.CurrTokenId = CSTI_Period) or (ImplicitPeriod))
         {$IFDEF PS_HAVEVARIANT}and (not (u.BaseType = btVariant)){$ENDIF}
        then
        begin
          if not ImplicitPeriod then
            FParser.Next;
          if u.BaseType = btRecord then
          begin
            t := FindSubR(FParser.GetToken, u);
            if (t = InvalidVal) and _HasTypeMember(Self, u, FParser.GetToken) then
            begin
              { a member through a value of the record: a method or property, r.Width, or a static one, r.Make(4),
                as in Delphi }
              ReadValueMember(x, u);
              exit;
            end;
            if t = InvalidVal then
            begin
              if ImplicitPeriod then exit;
              MakeError('', ecUnknownIdentifier, FParser.GetToken);
              x.Free;
              x := nil;
              exit;
            end;
            { a field of a call's result or of a field read so (F.r.a), or of a host's constant of a record, which
              has no value a script could be given (PreWriteOutRec): a fresh variable, zero, as Delphi reads a field
              of a typed constant }
            if (x is TPSValueProcNo) or (x is TPSValueReplace) or (x.ClassType = TPSValueData) then
            begin
              ImplicitPeriod := False;
              FParser.Next;

              tmp := AllocStackReg(u);
              { a call that fails to compile stops the expression: its error was recorded, the compile went on
                and the field of the uncalled result was read }
              if (x.ClassType <> TPSValueData) and not WriteCalculation(x,tmp) then
              begin
                tmp.Free;
                x.Free;
                x := nil;
                exit;
              end;
              TPSVar(BlockInfo.Proc.FProcVars[TPSValueAllocatedStackVar(tmp).LocalVarNo]).Use;

              rr := TPSSubNumber.Create;
              TPSValueVar(tmp).RecAdd(rr);
              TPSSubNumber(rr).SubNo := t;
              rr.aType := TPSRecordType(u).RecVal(t).FType;
              u := rr.aType;

              tmpn := TPSValueReplace.Create;
              with TPSValueReplace(tmpn) do
              begin
                FreeOldValue := true;
                FreeNewValue := true;
                OldValue := tmp;
                NewValue := AllocStackReg(u);
                PreWriteAllocated := true;
                ValuesAllocatedBeforeOutput := true;
              end;

              if not WriteCalculation(tmp,TPSValueReplace(tmpn).NewValue) then
              begin
                {MakeError('',ecInternalError,'');}
                tmpn.Free;
                x.Free;
                x := nil;
                exit;
              end;
              TPSValueReplace(tmpn).Keep := x;
              x := tmpn;
            end else
            begin
              if not (x is TPSValueVar) then begin
                MakeError('', ecVariableExpected, FParser.GetToken);
                x.Free;
                x := nil;
                exit;
              end;
              ImplicitPeriod := False;
              FParser.Next;
              rr := TPSSubNumber.Create;
              TPSValueVar(x).RecAdd(rr);
              TPSSubNumber(rr).SubNo := t;
              rr.aType := TPSRecordType(u).RecVal(t).FType;
              u := rr.aType;
            end;
          end
          {$IFDEF PS_HAVEVARIANT}
          else if (u.BaseType = btVariant) then break else
          {$ELSE}
          ;
          {$ENDIF}
          if _HasTypeMember(Self, _MemberType(Self, x, u), FParser.GetToken) then
          begin
            { a member of a helper, s.Trim, i.ToString, or a static one through the value, as in Delphi }
            ReadValueMember(x, u);
            exit;
          end else
          begin
            x.Free;
            MakeError('', ecSemicolonExpected, '');
            x := nil;
            exit;
          end;
        end
        else
          break;
      end;
    end;



    procedure CheckClassArrayProperty(var P: TPSValue; const VarType: TPSVariableType; VarNo: Cardinal);
    var
      Tempp: TPSValue;
      aType: TPSClassType;
      procno: Cardinal;
      Idx: TPSDelphiClassItem;
      Decl: TPSParametersDecl;
    begin
      if p = nil then exit;
      if (GetTypeNo(BlockInfo, p) = nil) or (GetTypeNo(BlockInfo, p).BaseType <> btClass) then exit;
      aType := TPSClassType(GetTypeNo(BlockInfo, p));
      if FParser.CurrTokenID = CSTI_OpenBlock then
      begin
        if not TPSClassType(aType).Cl.Property_Find('', Idx) then
        begin
          MakeError('', ecPeriodExpected, '');
          p.Free;
          p := nil;
          exit;
        end;
        if VarNo <> InvalidVal then
        begin
          if @FOnUseVariable <> nil then
           FOnUseVariable(Self, VarType, VarNo, BlockInfo.ProcNo, FParser.CurrTokenPos, '[Default]');
        end;
        Decl := TPSClassType(aType).Cl.Property_MakeHeader(Idx);
        tempp := p;
        P := TPSValueProcNo.Create;
        with TPSValueProcNo(P) do
        begin
          Parameters := TPSParameters.Create;
          Parameters.Add;
        end;
        if not (ReadParameters(True, TPSValueProc(P).Parameters) and
          ValidateParameters(BlockInfo, TPSValueProc(P).Parameters, Decl)) then
        begin
          tempp.Free;
          Decl.Free;
          p.Free;
          p := nil;
          exit;
        end;
        with TPSValueProcNo(p).Parameters[0] do
        begin
          Val := tempp;
          ExpectedType := GetTypeNo(BlockInfo, tempp);
        end;
        if FParser.CurrTokenId = CSTI_Assignment then
        begin
          FParser.Next;
          TempP := Calc(CSTI_SemiColon);
          if TempP = nil then
          begin
            Decl.Free;
            P.Free;
            p := nil;
            exit;
          end;
          with TPSValueProc(p).Parameters.Add do
          begin
            Val := Tempp;
            ExpectedType := at2ut(Decl.Result);
          end;
          if not TPSClassType(aType).Cl.Property_Set(Idx, procno) then
          begin
            Decl.Free;
            MakeError('', ecReadOnlyProperty, '');
            p.Free;
            p := nil;
            exit;
          end;
          TPSValueProcNo(p).ProcNo := procno;
          TPSValueProcNo(p).ResultType := nil;
        end
        else
        begin
          if not TPSClassType(aType).Cl.Property_Get(Idx, procno) then
          begin
            Decl.Free;
            MakeError('', ecWriteOnlyProperty, '');
            p.Free;
            p := nil;
            exit;
          end;
          TPSValueProcNo(p).ProcNo := procno;
          TPSValueProcNo(p).ResultType := TPSExternalProcedure(FProcs[procno]).RegProc.Decl.Result;
        end; // if FParser.CurrTokenId = CSTI_Assign
        Decl.Free;
      end;
    end;

    procedure CheckExtClass(var P: TPSValue; const VarType: TPSVariableType; VarNo: Cardinal; ImplicitPeriod: Boolean);
    var
      Temp, Idx: Cardinal;
      FType: TPSType;
      s: tbtString;

    begin
      FType := GetTypeNo(BlockInfo, p);
      if FType = nil then Exit;
      if FType.BaseType <> btExtClass then Exit;
      while (FParser.CurrTokenID = CSTI_Period) or ImplicitPeriod do
      begin
        if not ImplicitPeriod then
          FParser.Next;
        if FParser.CurrTokenID <> CSTI_Identifier then
        begin
          if ImplicitPeriod then exit;
          MakeError('', ecIdentifierExpected, '');
          p.Free;
          P := nil;
          Exit;
        end;
        s := FParser.GetToken;
        if TPSUndefinedClassType(FType).ExtClass.Func_Find(s, Idx) then
        begin
          FParser.Next;
          if not TPSUndefinedClassType(FType).ExtClass.Func_Call(Idx, Temp) then
          begin
            MakeError('', ecUnknownIdentifier, s);
            p.Free;
            P := nil;
            Exit;
          end;
          P := ReadProcParameters(Temp, P);
          if p = nil then
          begin
            Exit;
          end;
      end else
      begin
        if ImplicitPeriod then Exit;
        MakeError('', ecUnknownIdentifier, s);
        p.Free;
        P := nil;
        Exit;
      end;
      ImplicitPeriod := False;
      FType := GetTypeNo(BlockInfo, p);
      if (FType = nil) or (FType.BaseType <> btExtClass) then Exit;
      end; {while}
    end;

  procedure CheckClass(var P: TPSValue; const VarType: TPSVariableType; VarNo: Cardinal; ImplicitPeriod: Boolean);
  var
    ProcNo: Cardinal;
    Idx: TPSDelphiClassItem;
    FType: TPSType;
    TempP: TPSValue;
    Decl: TPSParametersDecl;
    s: TbtString;

    pinfo, pinfonew: TbtString;
    ppos: Cardinal;

  begin
    FType := GetTypeNo(BlockInfo, p);
    if FType = nil then Exit;
    pinfo := '';
    if (FType.BaseType <> btClass) then Exit;
    while (FParser.CurrTokenID = CSTI_Period) or ImplicitPeriod do
    begin
      if not ImplicitPeriod then
        FParser.Next;
      if FParser.CurrTokenID <> CSTI_Identifier then
      begin
        if ImplicitPeriod then Exit;
        MakeError('', ecIdentifierExpected, '');
        p.Free;
        P := nil;
        Exit;
      end;
      s := FParser.GetToken;
      if TPSClassType(FType).Cl.Func_Find(s, Idx) then
      begin
        FParser.Next;
        VarNo := InvalidVal;
        TPSClassType(FType).cl.Func_Call(Idx, ProcNo);
        P := ReadProcParameters(Procno, P);
        if p = nil then 
        begin
          Exit;
        end;
      end else
      begin
        if TPSClassType(FType).cl.Property_Find(s, Idx) then
        begin
          ppos := FParser.CurrTokenPos;
          pinfonew := FParser.OriginalToken;
          FParser.Next;
          if VarNo <> InvalidVal then
          begin
            if pinfo = '' then
              pinfo := pinfonew
            else
              pinfo := pinfo + '.' + pinfonew;
            if @FOnUseVariable <> nil then
              FOnUseVariable(Self, VarType, VarNo, BlockInfo.ProcNo, ppos, pinfo);
          end;
          Decl := TPSClassType(FType).cl.Property_MakeHeader(Idx);
          TempP := P;
          p := TPSValueProcNo.Create;
          with TPSValueProcNo(p) do
          begin
            Parameters := TPSParameters.Create;
            Parameters.Add;
            Pos := FParser.CurrTokenPos;
            row := FParser.Row;
            Col := FParser.Col;
          end;
          if Decl.ParamCount <> 0 then
          begin
            if not (ReadParameters(True, TPSValueProc(P).Parameters) and
              ValidateParameters(BlockInfo, TPSValueProc(P).Parameters, Decl)) then
            begin
              Tempp.Free;
              Decl.Free;
              p.Free;
              P := nil;
              Exit;
            end;
          end; // if
          with TPSValueProcNo(p).Parameters[0] do
          begin
            Val := TempP;
            ExpectedType := at2ut(GetTypeNo(BlockInfo, TempP));
          end;
          if FParser.CurrTokenId = CSTI_Assignment then
          begin
            FParser.Next;
            TempP := Calc(CSTI_SemiColon);
            if TempP = nil then
            begin
              Decl.Free;
              P.Free;
              p := nil;
              Exit;
            end;
            with TPSValueProc(p).Parameters.Add do
            begin
              Val := Tempp;
              ExpectedType := at2ut(Decl.Result);
              {$IFDEF DEBUG_INT3}
              if not ExpectedType.Used then asm int 3; end;
              {$ENDIF DEBUG_INT3}
            end;

            if not TPSClassType(FType).cl.Property_Set(Idx, ProcNo) then
            begin
              MakeError('', ecReadOnlyProperty, '');
              Decl.Free;
              p.Free;
              p := nil;
              Exit;
            end;
            TPSValueProcNo(p).ProcNo := Procno;
            TPSValueProcNo(p).ResultType := nil;
            Decl.Free;
            Exit;
          end else begin
            if not TPSClassType(FType).cl.Property_Get(Idx, ProcNo) then
            begin
              MakeError('', ecWriteOnlyProperty, '');
              Decl.Free;
              p.Free;
              p := nil;
              Exit;
            end;
            TPSValueProcNo(p).ProcNo := ProcNo;
            TPSValueProcNo(p).ResultType := TPSExternalProcedure(FProcs[ProcNo]).RegProc.Decl.Result;
          end; // if FParser.CurrTokenId = CSTI_Assign
          Decl.Free;
        end else if _HasTypeMember(Self, FType, s) then
        begin
          { a static member through a value of the class, o.Twice(2), of a nil one too, as in Delphi, or one of a
            helper bound by name }
          ReadValueMember(P, FType);
          if P = nil then
            Exit;
        end else
        begin
          if ImplicitPeriod then Exit;
          MakeError('', ecUnknownIdentifier, s);
          p.Free;
          P := nil;
          Exit;
        end;
      end;
        ImplicitPeriod := False;
        FType := GetTypeNo(BlockInfo, p);
        if (FType = nil) or (FType.BaseType <> btClass) then Exit;
      end; {while}
    end;
    { the members of an interface after it, and without PS_NOIDISPATCH those of
      a Variant, bound late; issue #121: outside Windows, where there is no
      IDispatch, an interface's methods went with it }
    procedure CheckIntf(var P: TPSValue; const VarType: TPSVariableType; VarNo: Cardinal; ImplicitPeriod: Boolean);
    var
      Procno: Cardinal;
      Idx: TPSInterfaceMethod;
      FType: TPSType;
      s: tbtString;

      CheckArrayProperty,HasArrayProperty:boolean;
    begin
      FType := GetTypeNo(BlockInfo, p);
      if FType = nil then exit;
      if (FType.BaseType <> btInterface) {$IFNDEF PS_NOIDISPATCH}and (Ftype.BaseType <> BtVariant) and (FType.BaseType <> btNotificationVariant){$ENDIF} then Exit;

      CheckArrayProperty:=(FParser.CurrTokenID=CSTI_OpenBlock) and
        (Ftype.BaseType = BtVariant);
      while (FParser.CurrTokenID = CSTI_Period)
      or ImplicitPeriod do begin

        HasArrayProperty:=CheckArrayProperty;
        if CheckArrayProperty then begin
         CheckArrayProperty:=false;
        end else begin
         if not ImplicitPeriod then
          FParser.Next;
        end;
//        if FParser.CurrTokenID <> CSTI_Identifier then
        if NOT ( (FParser.CurrTokenID = CSTI_Identifier) or ( (FType.BaseType in [btVariant, btInterface]) and (FParser.CurrTokenID >= CSTII_and) ) ) then
        begin
          if ImplicitPeriod then exit;
          if not HasArrayProperty then begin
           MakeError('', ecIdentifierExpected, '');
           p.Free;
           P := nil;
           Exit;
          end;
        end;
        {$IFNDEF PS_NOIDISPATCH}
        if (FType.BaseType = btVariant) or (FType.BaseType = btNotificationVariant) then
        begin
          if HasArrayProperty then begin
           s:='';
          end else begin
           s := FParser.OriginalToken;
           FParser.Next;
          end;
          ImplicitPeriod := False;
          FType := GetTypeNo(BlockInfo, p);
          p := ReadIDispatchParameters(s, TPSVariantType(FType), p);
          if (FType = nil) or (FType.BaseType <> btInterface) then Exit;
        end else
        {$ENDIF}
        begin
          { a keyword's GetToken is empty, the name of IUnknown's dummy methods }
          s := FastUppercase(FParser.OriginalToken);
          if (FType is TPSInterfaceType) and (TPSInterfaceType(FType).Intf.Func_Find(s, Idx)) then
          begin
            FParser.Next;
            TPSInterfaceType(FType).Intf.Func_Call(Idx, Procno);
            P := ReadProcParameters(Procno, P);
            if p = nil then
            begin
              Exit;
            end;
          end else
          begin
            if ImplicitPeriod then exit;
            MakeError('', ecUnknownIdentifier, s);
            p.Free;
            P := nil;
            Exit;
          end;
          ImplicitPeriod := False;
          FType := GetTypeNo(BlockInfo, p);
          if (FType = nil) or ((FType.BaseType <> btInterface) {$IFNDEF PS_NOIDISPATCH}and (Ftype.BaseType <> btVariant) and (Ftype.BaseType <> btNotificationVariant){$ENDIF}) then Exit;
        end;
      end; {while}
    end;
    function ExtCheckClassType(FType: TPSType; const ParserPos: Cardinal): TPSValue;
    var
      FType2: TPSType;
      ProcNo, Idx: Cardinal;
      Temp, ResV: TPSValue;
    begin
      if FParser.CurrTokenID = CSTI_OpenRound then
      begin
        FParser.Next;
        Temp := Calc(CSTI_CloseRound);
        if Temp = nil then
        begin
          Result := nil;
          exit;
        end;
        if FParser.CurrTokenID <> CSTI_CloseRound then
        begin
          temp.Free;
          MakeError('', ecCloseRoundExpected, '');
          Result := nil;
          exit;
        end;
        FType2 := GetTypeNo(BlockInfo, Temp);
        if (FType.basetype = BtClass) and (ftype2.BaseType = btClass) and (ftype <> ftype2) then
        begin
          if not TPSUndefinedClassType(FType2).ExtClass.CastToType(AT2UT(FType), ProcNo) then
          begin
            temp.Free;
            MakeError('', ecTypeMismatch, '');
            Result := nil;
            exit;
          end;
          Result := TPSValueProcNo.Create;
          TPSValueProcNo(Result).Parameters := TPSParameters.Create;
          TPSValueProcNo(Result).ResultType := at2ut(FType);
          TPSValueProcNo(Result).ProcNo := ProcNo;
          with TPSValueProcNo(Result).Parameters.Add do
          begin
            Val := Temp;
            ExpectedType := GetTypeNo(BlockInfo, temp);
          end;
          with TPSValueProcNo(Result).Parameters.Add do
          begin
            ExpectedType := at2ut(FindBaseType(btu32));
            Val := TPSValueData.Create;
            with TPSValueData(val) do
            begin
              SetParserPos(FParser);
              Data := NewVariant(ExpectedType);
              Data.tu32 := at2ut(FType).FinalTypeNo;
            end;
          end;
          FParser.Next;
          Exit;
        end;
        if (FType2 = nil) or not IsCompatibleType(FType, FType2, True) then
        begin
          temp.Free;
          MakeError('', ecTypeMismatch, '');
          Result := nil;
          exit;
        end;
        FParser.Next;
        Result := TPSUnValueOp.Create;
        TPSUnValueOp(Result).aType := AT2UT(FType);
        with TPSUnValueOp(Result) do
        begin
          Operator := otCast;
          Val1 := Temp;
          SetParserPos(FParser);
        end;
        exit;
      end;
      if FParser.CurrTokenId <> CSTI_Period then
      begin
        Result := nil;
        MakeError('', ecPeriodExpected, '');
        Exit;
      end;
      if FType.BaseType <> btExtClass then
      begin
        Result := nil;
        MakeError('', ecClassTypeExpected, '');
        Exit;
      end;
      FParser.Next;
      if not TPSUndefinedClassType(FType).ExtClass.ClassFunc_Find(FParser.GetToken, Idx) then
      begin
        Result := nil;
        MakeError('', ecUnknownIdentifier, FParser.OriginalToken);
        Exit;
      end;
      if not TPSUndefinedClassType(FType).ExtClass.ClassFunc_Call(Idx, ProcNo) then
      begin
        Result := nil;
        MakeError('', ecUnknownIdentifier, FParser.OriginalToken);
        Exit;
      end;
      FParser.Next;
      Temp := TPSValueData.Create;
      with TPSValueData(Temp) do
      begin
        Data := NewVariant(at2ut(FindBaseType(btu32)));
        Data.tu32 := at2ut(FType).FinalTypeNo;
      end;
      ResV := ReadProcParameters(ProcNo, Temp);
      if ResV <> nil then
      begin
        TPSValueProc(Resv).ResultType := at2ut(FType);
        Result := Resv;
      end else begin
        Result := nil;
      end;
    end;

    function CheckClassType(TypeNo: TPSType; const ParserPos: Cardinal): TPSValue;
    var
      lMember: TPSConstant;
      lState: TPSPascalParserStateData;
      lName: tbtString;
      lSelfType: TPSType;
      FType2: TPSType;
      ProcNo: Cardinal;
      Idx: IPointer;
      Temp, ResV: TPSValue;
      dta: PIfRVariant;
    begin
      if typeno.BaseType = btExtClass then
      begin
        Result := ExtCheckClassType(TypeNo, PArserPos);
        exit;
      end;
      if FParser.CurrTokenID = CSTI_OpenRound then
      begin
        FParser.Next;
        Temp := Calc(CSTI_CloseRound);
        if Temp = nil then
        begin
          Result := nil;
          exit;
        end;
        if FParser.CurrTokenID <> CSTI_CloseRound then
        begin
          temp.Free;
          MakeError('', ecCloseRoundExpected, '');
          Result := nil;
          exit;
        end;
        FType2 := GetTypeNo(BlockInfo, Temp);
        if ((typeno.BaseType = btClass){$IFNDEF PS_NOINTERFACES} or (TypeNo.basetype = btInterface){$ENDIF}) and
          (ftype2<>nil) and
          ((ftype2.BaseType = btClass){$IFNDEF PS_NOINTERFACES} or (ftype2.BaseType = btInterface){$ENDIF}) and (TypeNo <> ftype2) then
        begin
{$IFNDEF PS_NOINTERFACES}
          if FType2.basetype = btClass then
          begin
{$ENDIF}
          if not TPSClassType(FType2).Cl.CastToType(AT2UT(TypeNo), ProcNo) then
          begin
            temp.Free;
            MakeError('', ecTypeMismatch, '');
            Result := nil;
            exit;
          end;
{$IFNDEF PS_NOINTERFACES}
          end else begin
            if not TPSInterfaceType(FType2).Intf.CastToType(AT2UT(TypeNo), ProcNo) then
            begin
              temp.Free;
              MakeError('', ecTypeMismatch, '');
              Result := nil;
              exit;
            end;
          end;
{$ENDIF}
          Result := TPSValueProcNo.Create;
          TPSValueProcNo(Result).Parameters := TPSParameters.Create;
          TPSValueProcNo(Result).ResultType := at2ut(TypeNo);
          TPSValueProcNo(Result).ProcNo := ProcNo;
          with TPSValueProcNo(Result).Parameters.Add do
          begin
            Val := Temp;
            ExpectedType := GetTypeNo(BlockInfo, temp);
{$IFDEF DEBUG_INT3}
            if not ExpectedType.Used then asm int 3; end;
{$ENDIF DEBUG_INT3}
          end;
          with TPSValueProcNo(Result).Parameters.Add do
          begin
            ExpectedType := at2ut(FindBaseType(btu32));
{$IFDEF DEBUG_INT3}
            if not ExpectedType.Used then asm int 3; end;
{$ENDIF DEBUG_INT3}
            Val := TPSValueData.Create;
            with TPSValueData(val) do
            begin
              SetParserPos(FParser);
              Data := NewVariant(ExpectedType);
              Data.tu32 := at2ut(TypeNo).FinalTypeNo;
            end;
          end;
          FParser.Next;
          Exit;
        end;
        if (FType2=nil) or not IsCompatibleType(TypeNo, FType2, True) then
        begin
          temp.Free;
          MakeError('', ecTypeMismatch, '');
          Result := nil;
          exit;
        end;
        FParser.Next;
        Result := TPSUnValueOp.Create;
        with TPSUnValueOp(Result) do
        begin
          Operator := otCast;
          Val1 := Temp;
          SetParserPos(FParser);
          aType := AT2UT(TypeNo);
        end;

        exit;
      end else
      if FParser.CurrTokenId <> CSTI_Period then
      begin
        Result := TPSValueData.Create;
        Result.SetParserPos(FParser);
        New(dta);
        TPSValueData(Result).Data := dta;
        InitializeVariant(dta, at2ut(FindBaseType(btType)));
        dta.ttype := at2ut(TypeNo);
        Exit;
      end;
      { a member through its type, TE.x, as Delphi has it since 2009, and a scoped one only so }
      if (TypeNo.BaseType = btEnum) and (GetTypeCopyLink(TypeNo) is TPSEnumType) then
      begin
        FParser.Next;
        lMember := nil;
        if FParser.CurrTokenId = CSTI_Identifier then
          lMember := _EnumMember(Self, GetTypeCopyLink(TypeNo), FParser.OriginalToken);
        if lMember = nil then
        begin
          Result := nil;
          MakeError('', ecUnknownIdentifier, FParser.OriginalToken);
          Exit;
        end;
        Result := TPSValueData.Create;
        Result.SetParserPos(FParser);
        TPSValueData(Result).Data := NewVariant(lMember.Value.FType);
        CopyVariantContents(lMember.Value, TPSValueData(Result).Data);
        FParser.Next;
        Exit;
      end;
      lName := '';
      if TypeNo.BaseType <> btClass then
      begin
        { a static member of a record or another type, TFormatSettings.Create; else the error at the period }
        FParser.StateSave(lState, pslFull);
        FParser.Next;
        if FParser.CurrTokenId = CSTI_Identifier then
          lName := _TypeMember(Self, TypeNo, FParser.GetToken, lSelfType);
        if lName = '' then
        begin
          FParser.StateRestore(lState);
          Result := nil;
          MakeError('', ecClassTypeExpected, '');
          Exit;
        end;
      end else
      begin
        FParser.Next;
        if not TPSClassType(TypeNo).Cl.ClassFunc_Find(FParser.GetToken, Idx) then
        begin
          { a static member, TPath.Combine, a class property or class var, as in Delphi }
          lName := _TypeMember(Self, TypeNo, FParser.GetToken, lSelfType);
          if lName = '' then
          begin
            Result := nil;
            MakeError('', ecUnknownIdentifier, FParser.OriginalToken);
            Exit;
          end;
        end;
      end;
      if lName <> '' then
      begin
        { a member of a value, TRect.Width, has a Self the type is not: Delphi's E2076 }
        if lSelfType <> nil then
        begin
          Result := nil;
          MakeError('', ecCustomError, 'This form of method call only allowed for class methods');
          Exit;
        end;
        Result := ReadTypeMember(lName, nil);
        Exit;
      end;
      FParser.Next;
      TPSClassType(TypeNo).Cl.ClassFunc_Call(Idx, ProcNo);
      Temp := TPSValueData.Create;
      with TPSValueData(Temp) do
      begin
        Data := NewVariant(at2ut(FindBaseType(btu32)));
        Data.tu32 := at2ut(TypeNo).FinalTypeNo;
      end;
      ResV := ReadProcParameters(ProcNo, Temp);
      if ResV <> nil then
      begin
        TPSValueProc(Resv).ResultType := at2ut(TypeNo);
        Result := Resv;
      end else begin
        Result := nil;
      end;
    end;

  { aName (upper case, the parser at it) in a with of the class type aType, with TFoo do: a class function,
    class property or class var, read as TFoo.aName reads it. A constructor or an instance member is found but
    refused, as Delphi refuses it (E2124), so it hides a name outside. False where aType has no member of the
    name; aValue nil where one fails }
  function WithClassMember(aType: TPSType; const aName: tbtString; aFType: Byte; out aValue: TPSValue): Boolean;
  var
    lName: tbtString;
    lSelfType: TPSType;
    lIdx: IPointer;
    lItem: TPSDelphiClassItem;
    lCl: TPSCompileTimeClass;
  begin
    aValue := nil;
    lName := _TypeMember(Self, aType, aName, lSelfType);
    Result := lName <> '';
    if Result and (lSelfType = nil) then
    begin
      { a for's counter is a variable of the routine's own: Delphi's E1019 }
      if aFType = 1 then
        MakeError('', ecVariableExpected, aName)
      else
        aValue := ReadTypeMember(lName, nil);
      Exit;
    end;
    lCl := TPSClassType(aType).Cl;
    if not Result then
      Result := lCl.ClassFunc_Find(aName, lIdx) or lCl.Func_Find(aName, lItem) or lCl.Property_Find(aName, lItem);
    if Result then
      MakeError('', ecCustomError, 'Instance member ''' + FParser.OriginalToken + ''' inaccessible here');
  end;

  function GetIdentifier(const FType: Byte): TPSValue;
    {
      FType:
        0 = Anything
        1 = Only variables
        2 = Not constants
    }


  var
    vt: TPSVariableType;
    vno: Cardinal;
    TWith, Temp: TPSValue;
    l, h: Longint;
    s, u: tbtString;
    t: TPSConstant;
    Temp1: TPSType;
    temp2: CArdinal;
    bi: TPSBlockInfo;
    lOldRecCount: Integer;
    lConstRank: Longint;
    lBestRank: Longint;

  begin
    s := FParser.GetToken;

    bi := BlockInfo;
    while bi <> nil do
    begin
      for l := bi.WithList.Count -1 downto 0 do
      begin
        if TPSValueReplace(bi.WithList[l]).NewValue = nil then
        begin
          if WithClassMember(TPSValueData(TPSValueReplace(bi.WithList[l]).OldValue).Data.ttype, s, FType, Result) then
          begin
            vt := ivtGlobal;
            vno := InvalidVal;
            if Result <> nil then
              repeat
                Temp := Result;
                if Result <> nil then CheckFurther(Result, False);
                if Result <> nil then CheckClass(Result, vt, vno, False);
                if Result <> nil then CheckExtClass(Result, vt, vno, False);
                if Result <> nil then CheckIntf(Result, vt, vno, False);
                if Result <> nil then CheckProcCall(Result);
                if Result <> nil then CheckClassArrayProperty(Result, vt, vno);
                vno := InvalidVal;
              until (Result = nil) or (Temp = Result);
            Exit;
          end;
          Continue;
        end;
        TWith := TPSValueAllocatedStackVar.Create;
        TPSValueAllocatedStackVar(TWith).LocalVarNo := TPSValueAllocatedStackVar(TPSValueReplace(bi.WithList[l]).NewValue).LocalVarNo;
        Temp := TWith;
        VNo := TPSValueAllocatedStackVar(Temp).LocalVarNo;
        lOldRecCount := TPSValueVar(TWith).GetRecCount;
        vt := ivtVariable;
        if Temp = TWith then CheckFurther(TWith, True);
        if Temp = TWith then CheckClass(TWith, vt, vno, True);
        if Temp = TWith then  CheckExtClass(TWith, vt, vno, True);
        if (Temp <> TWith) or (Cardinal(lOldRecCount) <> TPSValueVar(TWith).GetRecCount) then
        begin
          { a for counter (FType 1) is no with subject's member, which the
            loop's body would read: Delphi refuses a field as a counter }
          if FType = 1 then
          begin
            TWith.Free;
            Result := nil;
            MakeError('', ecVariableExpected, s);
            Exit;
          end;
          repeat
            Temp := TWith;
            if TWith <> nil then CheckFurther(TWith, False);
            if TWith <> nil then CheckClass(TWith, vt, vno, False);
            if TWith <> nil then  CheckExtClass(TWith, vt, vno, False);
if TWith <> nil then CheckIntf(TWith, vt, vno, False);
            if TWith <> nil then CheckProcCall(TWith);
            if TWith <> nil then CheckClassArrayProperty(TWith, vt, vno);
            vno := InvalidVal;
          until (TWith = nil) or (Temp = TWith);
          Result := TWith;
          Exit;
        end;
        TWith.Free;
      end;
      bi := bi.FOwner;
    end;

    if (s = 'RESULT') and (BlockInfo.proc.Decl.Result <> nil) then
    begin
      begin
        BlockInfo.Proc.ResultUse;
        Result := TPSValueParamVar.Create;
        with TPSValueParamVar(Result) do
        begin
          SetParserPos(FParser);
          ParamNo := 0;
        end;
        vno := 0;
        vt := ivtParam;
        if @FOnUseVariable <> nil then
          FOnUseVariable(Self, vt, vno, BlockInfo.ProcNo, FParser.CurrTokenPos, '');
        FParser.Next;
        repeat
          Temp := Result;
          if Result <> nil then CheckFurther(Result, False);
          if Result <> nil then CheckClass(Result, vt, vno, False);
          if Result <> nil then  CheckExtClass(Result, vt, vno, False);
if Result <> nil then CheckIntf(Result, vt, vno, False);
          if Result <> nil then CheckProcCall(Result);
          if Result <> nil then CheckClassArrayProperty(Result, vt, vno);
          vno := InvalidVal;
        until (Result = nil) or (Temp = Result);
      end;
      exit;
    end;
    if BlockInfo.Proc.Decl.Result = nil then
      l := 0
    else
      l := 1;
    for h := 0 to BlockInfo.proc.Decl.ParamCount -1 do
    begin
      if BlockInfo.proc.Decl.Params[h].Name = s then
      begin
        Result := TPSValueParamVar.Create;
        with TPSValueParamVar(Result) do
        begin
          SetParserPos(FParser);
          ParamNo := l;
        end;
        vt := ivtParam;
        vno := L;
        if @FOnUseVariable <> nil then
          FOnUseVariable(Self, vt, vno, BlockInfo.ProcNo, FParser.CurrTokenPos, '');
        FParser.Next;
        repeat
          Temp := Result;
          if Result <> nil then CheckFurther(Result, False);
          if Result <> nil then CheckClass(Result, vt, vno, False);
          if Result <> nil then  CheckExtClass(Result, vt, vno, False);
if Result <> nil then CheckIntf(Result, vt, vno, False);
          if Result <> nil then CheckProcCall(Result);
          if Result <> nil then CheckClassArrayProperty(Result, vt, vno);
          vno := InvalidVal;
        until (Result = nil) or (Temp = Result);
        exit;
      end;
      Inc(l);
      GRFW(u);
    end;

    h := MakeHash(s);
    for l := 0 to BlockInfo.Proc.ProcVars.Count - 1 do
    begin
      if (PIFPSProcVar(BlockInfo.Proc.ProcVars[l]).NameHash = h) and
        (PIFPSProcVar(BlockInfo.Proc.ProcVars[l]).Name = s) then
      begin
        PIFPSProcVar(BlockInfo.Proc.ProcVars[l]).Use;
        vno := l;
        vt := ivtVariable;
        if @FOnUseVariable <> nil then
          FOnUseVariable(Self, vt, vno, BlockInfo.ProcNo, FParser.CurrTokenPos, '');
        Result := TPSValueLocalVar.Create;
        with TPSValueLocalVar(Result) do
        begin
          LocalVarNo := l;
          SetParserPos(FParser);
        end;
        FParser.Next;
        repeat
          Temp := Result;
          if Result <> nil then CheckFurther(Result, False);
          if Result <> nil then CheckClass(Result, vt, vno, False);
          if Result <> nil then  CheckExtClass(Result, vt, vno, False);
if Result <> nil then CheckIntf(Result, vt, vno, False);
          if Result <> nil then CheckProcCall(Result);
          if Result <> nil then CheckClassArrayProperty(Result, vt, vno);
          vno := InvalidVal;
        until (Result = nil) or (Temp = Result);

        exit;
      end;
    end;

    { a name several modules declare is the nearest scope's, as Delphi's scopes
      take it, whatever its kind; within one scope the order below }
    lBestRank := _NearestRank(Self, s);
    for l := 0 to FVars.Count - 1 do
    begin
      if (TPSVar(FVars[l]).NameHash = h) and
        (TPSVar(FVars[l]).Name = s)    {$IFDEF PS_USESSUPPORT} and
        (IsInLocalUnitList(TPSVar(FVars[l]).FDeclareUnit)) and
        (_ScopeRank(Self, TPSVar(FVars[l]).FDeclareUnit) >= lBestRank){$ENDIF} then
      begin
        TPSVar(FVars[l]).Use;
        Result := TPSValueGlobalVar.Create;
        with TPSValueGlobalVar(Result) do
        begin
          SetParserPos(FParser);
          GlobalVarNo := l;

        end;
        vt := ivtGlobal;
        vno := l;
        if @FOnUseVariable <> nil then
          FOnUseVariable(Self, vt, vno, BlockInfo.ProcNo, FParser.CurrTokenPos, '');
        FParser.Next;
        repeat
          Temp := Result;
          if Result <> nil then CheckNotificationVariant(Result);
          if Result <> nil then CheckFurther(Result, False);
          if Result <> nil then CheckClass(Result, vt, vno, False);
          if Result <> nil then  CheckExtClass(Result, vt, vno, False);
if Result <> nil then CheckIntf(Result, vt, vno, False);
          if Result <> nil then CheckProcCall(Result);
          if Result <> nil then CheckClassArrayProperty(Result, vt, vno);
          vno := InvalidVal;
        until (Result = nil) or (Temp = Result);
        exit;
      end;
    end;
    if _TypeRank(Self, s) >= lBestRank then
      Temp1 := FindType(FParser.GetToken)
    else
      Temp1 := nil;
    if Temp1 <> nil then
    begin
      l := FParser.CurrTokenPos;
      if FType = 1 then
      begin
        Result := nil;
        MakeError('', ecVariableExpected, FParser.OriginalToken);
        exit;
      end;
      vt := ivtGlobal;
      vno := InvalidVal;
      FParser.Next;
      Result := CheckClassType(Temp1, l);
        repeat
          Temp := Result;
          if Result <> nil then CheckFurther(Result, False);
          if Result <> nil then CheckClass(Result, vt, vno, False);
          if Result <> nil then  CheckExtClass(Result, vt, vno, False);
if Result <> nil then CheckIntf(Result, vt, vno, False);
          if Result <> nil then CheckProcCall(Result);
          if Result <> nil then CheckClassArrayProperty(Result, vt, vno);
          vno := InvalidVal;
        until (Result = nil) or (Temp = Result);

      exit;
    end;
    if _ProcRank(Self, s) >= lBestRank then
      Temp2 := FindProc(FParser.GetToken)
    else
      Temp2 := InvalidVal;
    if Temp2 <> InvalidVal then
    begin
      if FType = 1 then
      begin
        Result := nil;
        MakeError('', ecVariableExpected, FParser.OriginalToken);
        exit;
      end;
      FParser.Next;
      Result := ReadProcParameters(Temp2, nil);
      if Result = nil then
        exit;
      Result.SetParserPos(FParser);
      vt := ivtGlobal;
      vno := InvalidVal;
      repeat
        Temp := Result;
        if Result <> nil then CheckFurther(Result, False);
        if Result <> nil then CheckClass(Result, vt, vno, False);
        if Result <> nil then  CheckExtClass(Result, vt, vno, False);
if Result <> nil then CheckIntf(Result, vt, vno, False);
        if Result <> nil then CheckProcCall(Result);
        if Result <> nil then CheckClassArrayProperty(Result, vt, vno);
        vno := InvalidVal;
      until (Result = nil) or (Temp = Result);
      exit;
    end;
    t := _NearestConstant(Self, s, lConstRank);
    if t <> nil then
    begin
      if FType <> 0 then
      begin
        Result := nil;
        MakeError('', ecVariableExpected, FParser.OriginalToken);
        exit;
      end;
      fparser.next;
      Result := TPSValueData.Create;
      with TPSValueData(Result) do
      begin
        SetParserPos(FParser);
        Data := NewVariant(at2ut(t.Value.FType));
        CopyVariantContents(t.Value, Data);
        { a type reference is written with the number of the type it names,
          which only a used type has }
        if Data.FType.BaseType = btType then
          Data.ttype := at2ut(Data.ttype);
        FRealText := _ConstantRealText(t);
      end;
      vt := ivtGlobal;
      vno := InvalidVal;
      repeat
        Temp := Result;
        if Result <> nil then CheckFurther(Result, False);
        if Result <> nil then CheckClass(Result, vt, vno, False);
        if Result <> nil then  CheckExtClass(Result, vt, vno, False);
if Result <> nil then CheckIntf(Result, vt, vno, False);
        if Result <> nil then CheckProcCall(Result);
        if Result <> nil then CheckClassArrayProperty(Result, vt, vno);
        vno := InvalidVal;
      until (Result = nil) or (Temp = Result);
      exit;
    end;
    Result := nil;
    MakeError('', ecUnknownIdentifier, FParser.OriginalToken);
  end;

  function calc(endOn: TPSPasToken): TPSValue;
    function TryEvalConst(var P: TPSValue): Boolean; forward;


    function ReadExpression: TPSValue; forward;
    function ReadTerm: TPSValue; forward;
    function ReadFactor: TPSValue;
    var
      NewVar: TPSValue;
      lPrev: TPSValue;
      lState: TPSPascalParserStateData;
      lMember: Boolean;
      NewVarU: TPSUnValueOp;
      Proc: TPSProcedure;
      GetTypeNoValue: TPSType;
      function ReadArray: Boolean;
      var
        tmp, tmp2: TPSValue;
        RStart, RStop, RVal: Longint;
        RType: TPSType;

        // constant ordinal value of a set/array literal element ('a', 5, enum, ...)
        function OrdValueOf(P: TPSValue; var v: Longint): Boolean;
        begin
          Result := P is TPSValueData;
          if not Result then Exit;
          case TPSValueData(P).Data.FType.BaseType of
            btChar, btAnsiChar: v := Ord(TPSValueData(P).Data.tchar);
            {$IFNDEF PS_NOWIDESTRING}
            btWideChar: v := Ord(TPSValueData(P).Data.twidechar);
            {$ENDIF}
            btU8: v := TPSValueData(P).Data.tu8;
            btS8: v := TPSValueData(P).Data.ts8;
            btU16: v := TPSValueData(P).Data.tu16;
            btS16: v := TPSValueData(P).Data.ts16;
            btEnum, btU32: v := Longint(TPSValueData(P).Data.tu32);
            btS32: v := TPSValueData(P).Data.ts32;
          else
            Result := False;
          end;
        end;

        function SameOrdFamily(a, b: TPSType): Boolean;
        begin
          if a.BaseType = btEnum then
            Result := a = b
          else if a.BaseType in [btChar, btAnsiChar{$IFNDEF PS_NOWIDESTRING}, btWideChar{$ENDIF}] then
            Result := b.BaseType in [btChar, btAnsiChar{$IFNDEF PS_NOWIDESTRING}, btWideChar{$ENDIF}]
          else
            Result := IsIntType(a.BaseType) and IsIntType(b.BaseType);
        end;

        function MakeOrdConst(aType: TPSType; v: Longint): TPSValue;
        begin
          Result := TPSValueData.Create;
          Result.SetParserPos(FParser);
          TPSValueData(Result).Data := NewVariant(aType);
          case aType.BaseType of
            btChar, btAnsiChar: TPSValueData(Result).Data.tchar := TbtChar(v);
            {$IFNDEF PS_NOWIDESTRING}
            btWideChar: TPSValueData(Result).Data.twidechar := TbtWideChar(v);
            {$ENDIF}
            btU8: TPSValueData(Result).Data.tu8 := TbtU8(v);
            btS8: TPSValueData(Result).Data.ts8 := TbtS8(v);
            btU16: TPSValueData(Result).Data.tu16 := TbtU16(v);
            btS16: TPSValueData(Result).Data.ts16 := TbtS16(v);
            btEnum, btU32: TPSValueData(Result).Data.tu32 := TbtU32(v);
            btS32: TPSValueData(Result).Data.ts32 := TbtS32(v);
          end;
        end;

      begin
        Result := False;
        FParser.Next;
        NewVar := TPSValueArray.Create;
        NewVar.SetParserPos(FParser);
        if FParser.CurrTokenID <> CSTI_CloseBlock then
        begin
          while True do
          begin
            tmp := nil;
            Tmp := ReadExpression();
            if Tmp = nil then
            begin
              NewVar.Free;
              exit;
            end;
            if not TryEvalConst(tmp) then
            begin
              tmp.Free;
              NewVar.Free;
              exit;
            end;
            if FParser.CurrTokenID = CSTI_TwoDots then
            begin
              // range like ['0'..'9']: expand into individual constant elements;
              // both bounds must be constant ordinals of the same family
              FParser.Next;
              tmp2 := ReadExpression();
              if tmp2 = nil then
              begin
                tmp.Free;
                NewVar.Free;
                exit;
              end;
              if (not TryEvalConst(tmp2)) or (not OrdValueOf(tmp, RStart)) or
                (not OrdValueOf(tmp2, RStop)) or
                (not SameOrdFamily(TPSValueData(tmp).Data.FType, TPSValueData(tmp2).Data.FType)) or
                (RStop - RStart >= 256) then // a set holds at most 256 elements
              begin
                MakeError('', ecTypeMismatch, '');
                tmp.Free;
                tmp2.Free;
                NewVar.Free;
                exit;
              end;
              tmp2.Free;
              if RStop >= RStart then
              begin
                RType := TPSValueData(tmp).Data.FType;
                TPSValueArray(NewVar).Add(tmp);
                for RVal := RStart + 1 to RStop do
                  TPSValueArray(NewVar).Add(MakeOrdConst(RType, RVal));
              end
              else // like Delphi: an inverted range yields no elements
                tmp.Free;
            end
            else
              TPSValueArray(NewVar).Add(tmp);
            if FParser.CurrTokenID = CSTI_CloseBlock then Break;
            if FParser.CurrTokenID <> CSTI_Comma then
            begin
              MakeError('', ecCloseBlockExpected, '');
              NewVar.Free;
              exit;
            end;
            FParser.Next;
          end;
        end;
        FParser.Next;
        Result := True;
      end;

      function CallAssigned(P: TPSValue): TPSValue;
      var
        temp: TPSValueProcNo;
      begin
        temp := TPSValueProcNo.Create;
        temp.ProcNo := FindProc('!ASSIGNED');
        temp.ResultType := at2ut(FDefaultBoolType);
        temp.Parameters := TPSParameters.Create;
        with Temp.Parameters.Add do
        begin
          Val := p;
          ExpectedType := GetTypeNo(BlockInfo, p);
{$IFDEF DEBUG_INT3}
          if not ExpectedType.Used then asm int 3; end;
{$ENDIF DEBUG_INT3}
          FParamMode := pmIn;
        end;
        Result := Temp;
      end;

      { a small integer's successor and predecessor are Integers, as in Delphi: an enumeration's stay what they are }
      function SuccPredType(aType: TPSType): TPSType;
      begin
        Result := aType;
        if (Result <> nil) and (Result.BaseType in [btU8, btS8, btU16, btS16]) then
          Result := FindBaseType(btS32);
      end;

      function CallSucc(P: TPSValue): TPSValue;
      var
        temp: TPSBinValueOp;
      begin
        temp := TPSBinValueOp.Create;
        temp.SetParserPos(FParser);
        temp.FOperator := otAdd;
        temp.FVal2 := TPSValueData.Create;
        TPSValueData(Temp.FVal2).Data := NewVariant(FindBaseType(bts32));
        TPSValueData(Temp.FVal2).Data.ts32 := 1;
        temp.FVal1 := p;
        Temp.FType := SuccPredType(GetTypeNo(BlockInfo, P));
        result := temp;
      end;

      function CallPred(P: TPSValue): TPSValue;
      var
        temp: TPSBinValueOp;
      begin
        temp := TPSBinValueOp.Create;
        temp.SetParserPos(FParser);
        temp.FOperator := otSub;
        temp.FVal2 := TPSValueData.Create;
        TPSValueData(Temp.FVal2).Data := NewVariant(FindBaseType(bts32));
        TPSValueData(Temp.FVal2).Data.ts32 := 1;
        temp.FVal1 := p;
        Temp.FType := SuccPredType(GetTypeNo(BlockInfo, P));
        result := temp;
      end;

    begin
      Result := nil;
      NewVar := nil;
      case fParser.CurrTokenID of
        CSTI_OpenBlock:
          begin
            if not ReadArray then
              Exit;
          end;
        CSTII_Not:
        begin
          FParser.Next;
          NewVar := ReadFactor;
          if NewVar = nil then
            Exit;
          NewVarU := TPSUnValueOp.Create;
          NewVarU.SetParserPos(FParser);
          NewVarU.aType := GetTypeNo(BlockInfo, NewVar);
          NewVarU.Operator := otNot;
          NewVarU.Val1 := NewVar;
          NewVar := NewVarU;
        end;
        CSTI_Plus:
        begin
          FParser.Next;
          NewVar := ReadTerm;
          if NewVar = nil then
            Exit;
        end;
        CSTI_Minus:
        begin
          FParser.Next;
          if FParser.CurrTokenId in [CSTI_HexInt, CSTI_Integer] then
          begin
            { See CSTI_HexInt, CSTI_Integer below }
            NewVar := TPSValueData.Create;
            NewVar.SetParserPos(FParser);
            TPSValueData(NewVar).Data := ReadInteger(tbtString('-') + FParser.GetToken);
            if TPSValueData(NewVar).Data = nil then
            begin
              NewVar.Free;
              Result := nil;
              exit;
            end;
            FParser.Next;
          end else begin
            NewVar := ReadTerm;
            if NewVar = nil then
            begin
              Result := nil;
              exit;
            end;
            NewVarU := TPSUnValueOp.Create;
            NewVarU.SetParserPos(FParser);
            NewVarU.aType := GetTypeNo(BlockInfo, NewVar);
            { a negated unsigned value is signed, as in Delphi: an Integer for a Byte or Word, an Int64 for a
              Cardinal -- as an operand it is computed in a temporary of this type }
            if NewVarU.aType <> nil then
              case NewVarU.aType.BaseType of
                btU8, btU16, btS8, btS16: NewVarU.aType := at2ut(FindBaseType(btS32));
                {$IFNDEF PS_NOINT64}
                btU32: NewVarU.aType := at2ut(FindBaseType(btS64));
                {$ENDIF}
              end;
            NewVarU.Operator := otMinus;
            NewVarU.Val1 := NewVar;
            NewVar := NewVarU;
          end;
        end;
        CSTII_Nil:
          begin
            FParser.Next;
            NewVar := TPSValueNil.Create;
            NewVar.SetParserPos(FParser);
          end;
        CSTI_AddressOf:
          begin
            FParser.Next;
            if FParser.CurrTokenID <> CSTI_Identifier then
            begin
              MakeError('', ecIdentifierExpected, '');
              exit;
            end;
            NewVar := TPSValueProcPtr.Create;
            NewVar.SetParserPos(FParser);
            if not _LocalOrParamNamed(BlockInfo.Proc, FParser.GetToken) and
               (_ProcRank(Self, FParser.GetToken) >= _NearestRank(Self, FParser.GetToken)) then
              TPSValueProcPtr(NewVar).ProcPtr := FindProc(FParser.GetToken)
            else
              TPSValueProcPtr(NewVar).ProcPtr := InvalidVal;
            if TPSValueProcPtr(NewVar).ProcPtr = InvalidVal then
            begin
              MakeError('', ecUnknownIdentifier, FParser.OriginalToken);
              NewVar.Free;
              exit;
            end;
            Proc := FProcs[TPSValueProcPtr(NewVar).ProcPtr];
            if Proc.ClassType <> TPSInternalProcedure then
            begin
              MakeError('', ecUnknownIdentifier, FParser.OriginalToken);
              NewVar.Free;
              exit;
            end;
            FParser.Next;
          end;
        CSTI_OpenRound:
          begin
            FParser.Next;
            NewVar := ReadExpression();
            if NewVar = nil then
              exit;
            if FParser.CurrTokenId <> CSTI_CloseRound then
            begin
              NewVar.Free;
              MakeError('', ecCloseRoundExpected, '');
              exit;
            end;
            FParser.Next;
          end;
        CSTI_Char, CSTI_String:
          begin
            NewVar := TPSValueData.Create;
            NewVar.SetParserPos(FParser);
            TPSValueData(NewVar).Data := ReadString;
            if TPSValueData(NewVar).Data = nil then
            begin
              NewVar.Free;
              exit;
            end;
          end;
        CSTI_HexInt, CSTI_Integer:
          begin
            { Also see CSTI_Minus above }
            NewVar := TPSValueData.Create;
            NewVar.SetParserPos(FParser);
            TPSValueData(NewVar).Data := ReadInteger(FParser.GetToken);
            if TPSValueData(NewVar).Data = nil then
            begin
              NewVar.Free;
              Result := nil;
              exit;
            end;
            FParser.Next;
          end;
        CSTI_Real:
          begin
            NewVar := TPSValueData.Create;
            NewVar.SetParserPos(FParser);
            TPSValueData(NewVar).Data := ReadReal(FParser.GetToken);
            TPSValueData(NewVar).FRealText := FParser.GetToken;
            FParser.Next;
          end;
        CSTII_Ord:
          begin
            FParser.Next;
            if fParser.Currtokenid <> CSTI_OpenRound then
            begin
              MakeError('', ecOpenRoundExpected, '');
              exit;
            end;
            FParser.Next;
            NewVar := ReadExpression();
            if NewVar = nil then
              exit;
            if FParser.CurrTokenId <> CSTI_CloseRound then
            begin
              NewVar.Free;
              MakeError('', ecCloseRoundExpected, '');
              exit;
            end;
            GetTypeNoValue := GetTypeNo(BlockInfo, NewVar);
            if (GetTypeNoValue = nil) or not ((GetTypeNoValue.BaseType = btChar) or
            (GetTypeNoValue.BaseType = btAnsiChar) or
            {$IFNDEF PS_NOWIDESTRING} (GetTypeNoValue.BaseType = btWideChar) or{$ENDIF}
            (GetTypeNoValue.BaseType = btEnum) or (IsIntType(GetTypeNoValue.BaseType))) then
            begin
              NewVar.Free;
              MakeError('', ecTypeMismatch, '');
              exit;
            end;
            NewVarU := TPSUnValueOp.Create;
            NewVarU.SetParserPos(FParser);
            NewVarU.Operator := otCast;
            { Ord's value is signed, as in Delphi, unless its operand is a UInt64 }
            {$IFNDEF PS_NOINT64}
            if GetTypeNo(BlockInfo, NewVar).BaseType = btU64 then
              NewVarU.FType := at2ut(FindBaseType(btu64))
            else
              NewVarU.FType := at2ut(FindBaseType(bts64));
            {$ELSE}
            NewVarU.FType := at2ut(FindBaseType(bts32));
            {$ENDIF}
            NewVarU.Val1 := NewVar;
            NewVar := NewVarU;
            FParser.Next;
          end;
        CSTII_Chr:
          begin
            FParser.Next;
            if fParser.Currtokenid <> CSTI_OpenRound then
            begin
              MakeError('', ecOpenRoundExpected, '');
              exit;
            end;
            FParser.Next;
            NewVar := ReadExpression();
            if NewVar = nil then
              exit;
            if FParser.CurrTokenId <> CSTI_CloseRound then
            begin
              NewVar.Free;
              MakeError('', ecCloseRoundExpected, '');
              exit;
            end;
            if (GetTypeNo(BlockInfo, NewVar) = nil) or not (IsIntType(GetTypeNo(BlockInfo, NewVar).BaseType)) then
            begin
              NewVar.Free;
              MakeError('', ecTypeMismatch, '');
              exit;
            end;
            NewVarU := TPSUnValueOp.Create;
            NewVarU.SetParserPos(FParser);
            NewVarU.Operator := otCast;
            NewVarU.FType := at2ut(FindBaseType({$IFNDEF PS_NOWIDESTRING}btWideChar{$ELSE}btChar{$ENDIF}));
            NewVarU.Val1 := NewVar;
            NewVar := NewVarU;
            FParser.Next;
          end;
        CSTI_Identifier:
          begin
            if (FParser.GetToken = 'SUCC') and not NameIsDeclared(BlockInfo.Proc, 'SUCC') then
            begin
              FParser.Next;
              if FParser.CurrTokenID <> CSTI_OpenRound then
              begin
                MakeError('', ecOpenRoundExpected, '');
                exit;
              end;
              FParser.Next;
              NewVar := ReadExpression;
              if NewVar = nil then
                exit;
              GetTypeNoValue := GetTypeNo(BlockInfo, NewVar);
              if (GetTypeNoValue = nil) or (not IsIntType(GetTypeNoValue.BaseType) and
                (GetTypeNoValue.BaseType <> btEnum)) then
              begin
                NewVar.Free;
                MakeError('', ecTypeMismatch, '');
                exit;
              end;
              if FParser.CurrTokenID <> CSTI_CloseRound then
              begin
                NewVar.Free;
                MakeError('', eccloseRoundExpected, '');
                exit;
              end;
              NewVar := CallSucc(NewVar);
              FParser.Next;
            end else
            if (FParser.GetToken = 'PRED') and not NameIsDeclared(BlockInfo.Proc, 'PRED') then
            begin
              FParser.Next;
              if FParser.CurrTokenID <> CSTI_OpenRound then
              begin
                MakeError('', ecOpenRoundExpected, '');
                exit;
              end;
              FParser.Next;
              NewVar := ReadExpression;
              if NewVar = nil then
                exit;
              GetTypeNoValue := GetTypeNo(BlockInfo, NewVar);
              if (GetTypeNoValue = nil) or (not IsIntType(GetTypeNoValue.BaseType) and
                (GetTypeNoValue.BaseType <> btEnum)) then
              begin
                NewVar.Free;
                MakeError('', ecTypeMismatch, '');
                exit;
              end;
              if FParser.CurrTokenID <> CSTI_CloseRound then
              begin
                NewVar.Free;
                MakeError('', eccloseRoundExpected, '');
                exit;
              end;
              NewVar := CallPred(NewVar);
              FParser.Next;
            end else
            if (FParser.GetToken = 'ASSIGNED') and not NameIsDeclared(BlockInfo.Proc, 'ASSIGNED') then
            begin
              FParser.Next;
              if FParser.CurrTokenID <> CSTI_OpenRound then
              begin
                MakeError('', ecOpenRoundExpected, '');
                exit;
              end;
              FParser.Next;
              NewVar := GetIdentifier(0);
              if NewVar = nil then
              begin
                result := nil;
                exit;
              end;
              GetTypeNoValue := GetTypeNo(BlockInfo, NewVar);
              if (GetTypeNoValue = nil) or
                ((GetTypeNoValue.BaseType <> btClass) and
                (GetTypeNoValue.BaseType <> btProcPtr) and
                (GetTypeNoValue.BaseType <> btArray) and
                (GetTypeNoValue.BaseType <> btInterface) and
                (GetTypeNoValue.BaseType <> btPChar) and

                {$IFNDEF PS_NOWIDESTRING}
                (GetTypeNoValue.BaseType <> btPWideChar) and
                (GetTypeNoValue.BaseType <> btWideString) and
                (GetTypeNoValue.BaseType <> btUnicodeString) and
                {$ENDIF}
                (GetTypeNoValue.BaseType <> btPAnsiChar) and
                (GetTypeNoValue.BaseType <> btAnsiString) and
                (GetTypeNoValue.BaseType <> btVariant) and
                (GetTypeNoValue.BaseType <> btString)) then
              begin
                NewVar.Free;
                MakeError('', ecTypeMismatch, '');
                exit;
              end;
              if FParser.CurrTokenID <> CSTI_CloseRound then
              begin
                NewVar.Free;
                MakeError('', eccloseRoundExpected, '');
                exit;
              end;
              NewVar := CallAssigned(NewVar);
              FParser.Next;
            end  else
            begin
              NewVar := GetIdentifier(0);
              if NewVar = nil then
                exit;
            end;
          end;
      else
        begin
          MakeError('', ecSyntaxError, '');
          exit;
        end;
      end; {case}
      { a member of a literal's or a parenthesized expression's type, 'ab'.Length, (i + 1).ToString, as in Delphi }
      while (NewVar <> nil) and (FParser.CurrTokenId = CSTI_Period) do
      begin
        { only a member: anything else after the period stays the error it was, [1 . . 2] }
        FParser.StateSave(lState, pslFull);
        FParser.Next;
        lMember := (FParser.CurrTokenId = CSTI_Identifier) and
          _HasTypeMember(Self, _MemberType(Self, NewVar, GetTypeNo(BlockInfo, NewVar)), FParser.GetToken);
        FParser.StateRestore(lState);
        if not lMember then
          Break;
        lPrev := NewVar;
        CheckFurther(NewVar, False);
        if NewVar <> nil then
          CheckClass(NewVar, ivtGlobal, InvalidVal, False);
        if (NewVar = nil) or (NewVar = lPrev) then
          Break;
      end;
      Result := NewVar;
    end; // ReadFactor

    { a literal >= 0 counts as unsigned beside an unsigned operand, as in Delphi }
    function IsNonNegativeConst(aVal: TPSValue): Boolean;
    begin
      Result := False;
      if (aVal is TPSValueData) and (TPSValueData(aVal).Data <> nil) then
        case TPSValueData(aVal).Data^.FType.BaseType of
          btS8: Result := TPSValueData(aVal).Data^.ts8 >= 0;
          btS16: Result := TPSValueData(aVal).Data^.ts16 >= 0;
          btS32: Result := TPSValueData(aVal).Data^.ts32 >= 0;
        end;
    end;

    { the type two integer operands are computed in, as in Delphi: Integer up to 32 bits, a Cardinal
      stays one with an unsigned operand and goes to Int64 with a signed one, a 64-bit operand wins,
      and the product of two narrow unsigned operands is a Cardinal.
      Keeping the left type gave 188 for a Byte 100 * 7 and 253 for a Byte 10 div -3 }
    function IntResultType(t1, t2: TPSType; p1, p2: TPSValue; aCmd: TPSBinOperatorType): TPSType;
    var
      lBase, b1, b2: TPSBaseType;
    begin
      b1 := t1.BaseType;
      b2 := t2.BaseType;
      if IsNonNegativeConst(p1) then
        b1 := btU8;
      if IsNonNegativeConst(p2) then
        b2 := btU8;
      {$IFNDEF PS_NOUINT64}
      if (b1 = btU64) or (b2 = btU64) then
        lBase := btU64
      else
      {$ENDIF}
      {$IFNDEF PS_NOINT64}
      if (b1 = btS64) or (b2 = btS64) or
        ((b1 = btU32) and (b2 in [btS8, btS16, btS32])) or
        ((b2 = btU32) and (b1 in [btS8, btS16, btS32])) then
        lBase := btS64
      else
      {$ENDIF}
      if (b1 = btU32) or (b2 = btU32) or
        ((aCmd = otMul) and (b1 in [btU8, btU16]) and (b2 in [btU8, btU16])) or
        ((aCmd in [otShl, otShr]) and (t1.BaseType in [btU8, btU16])) then
        lBase := btU32
      else
        lBase := btS32;
      if lBase = t1.BaseType then
        Result := t1
      else if lBase = t2.BaseType then
        Result := t2
      else
        Result := at2ut(FindBaseType(lBase));
    end;

    { the type of an operation with a real: a real operand's, the wider of two (Delphi computes in Extended where it
      can), Extended for a Currency with another real }
    function RealResultType(t1, t2: TPSType; p1, p2: TPSValue): TPSType;
    begin
      if not IsRealType(t1.BaseType) then
        Result := t2
      { a real constant beside a Currency is made a Currency }
      else if (t1.BaseType = btCurrency) and (p2 is TPSValueData) then
        Result := t1
      else if (t2.BaseType = btCurrency) and (p1 is TPSValueData) then
        Result := t2
      else if ((t1.BaseType = btCurrency) and (t2.BaseType in [btSingle, btDouble, btExtended])) or
        ((t2.BaseType = btCurrency) and (t1.BaseType in [btSingle, btDouble, btExtended])) then
        Result := at2ut(FindBaseType(btExtended))
      else if (t2.BaseType = btDouble) and (t1.BaseType = btSingle) then
        Result := t2
      else if (t2.BaseType = btExtended) and (t1.BaseType in [btSingle, btDouble]) then
        Result := t2
      else
        Result := t1;
    end;

    { the operand compared with a Pointer is cast to it: the run time compares two numbers }
    procedure PointerOperands(f: TPSBinValueOp);
    var
      t1, t2: TPSType;

      function Cast(aVal: TPSValue; aType: TPSType): TPSValue;
      begin
        Result := TPSUnValueOp.Create;
        Result.Pos := aVal.Pos;
        Result.Row := aVal.Row;
        Result.Col := aVal.Col;
        TPSUnValueOp(Result).Operator := otCast;
        TPSUnValueOp(Result).aType := aType;
        TPSUnValueOp(Result).Val1 := aVal;
      end;

    begin
      if f.aType = nil then
        exit;
      t1 := GetTypeNo(BlockInfo, f.Val1);
      t2 := GetTypeNo(BlockInfo, f.Val2);
      if (t1 = nil) or (t2 = nil) or (IsScriptPointer(t1) = IsScriptPointer(t2)) then
        exit;
      if IsScriptPointer(t1) then
        f.Val2 := Cast(f.Val2, t1)
      else
        f.Val1 := Cast(f.Val1, t2);
    end;

    function GetResultType(p1, P2: TPSValue; Cmd: TPSBinOperatorType): TPSType;
    var
      pp, t1, t2: PIFPSType;
    begin
      Result := nil;
      t1 := GetTypeNo(BlockInfo, p1);
      t2 := GetTypeNo(BlockInfo, P2);
      { a script's Pointer, as Delphi's: compared with a pointer -- another, a P-char, an object, a dynamic array -- and
        with no number; PointerOperands makes the other a Pointer }
      if (t1 <> nil) and (t2 <> nil) and (IsScriptPointer(t1) or IsScriptPointer(t2)) then
      begin
        if IsScriptPointer(t1) then
          pp := GetTypeCopyLink(t2)
        else
          pp := GetTypeCopyLink(t1);
        { = and <> with any pointer, an order only against a P-char (Delphi: E2015 for two Pointers) }
        if ((Cmd in [otEqual, otNotEqual]) and (IsScriptPointer(pp) or (pp.BaseType in [btPChar, btPAnsiChar, btClass, btArray
          {$IFNDEF PS_NOWIDESTRING}, btPWideChar{$ENDIF}]))) or
          ((Cmd in [otLess, otGreater, otLessEqual, otGreaterEqual]) and
          (pp.BaseType in [btPChar, btPAnsiChar{$IFNDEF PS_NOWIDESTRING}, btPWideChar{$ENDIF}])) then
          Result := AT2UT(FDefaultBoolType);
        exit;
      end;
      if (t1 = nil) or (t2 = nil) then
      begin
        if ((p1.ClassType = TPSValueNil) or (p2.ClassType = TPSValueNil)) and ((t1 <> nil) or (t2 <> nil)) then
        begin
          if p1.ClassType = TPSValueNil then
            pp := t2
          else
            pp := t1;
          if (pp.BaseType = btPchar) or (pp.BaseType = btPAnsiChar) or {$IFNDEF PS_NOWIDESTRING}(pp.BaseType = btPWideChar) or {$ENDIF}(pp.BaseType = btString) or (pp.BaseType = btClass) {$IFNDEF PS_NOINTERFACES}or (pp.BaseType =btInterface){$ENDIF} or (pp.BaseType = btProcPtr) or
            IsScriptPointer(pp) then
            Result := AT2UT(FDefaultBoolType);
          exit;
        end;
        exit;
      end;
      case Cmd of
        otAdd: {plus}
          begin
            if ((t1.BaseType = btVariant) or (t1.BaseType = btNotificationVariant)) and (
              ((t2.BaseType = btVariant) or (t2.BaseType = btNotificationVariant)) or
              (t2.BaseType = btString) or
              {$IFNDEF PS_NOWIDESTRING}
              (t2.BaseType = btwideString) or
              (t2.BaseType = btUnicodestring) or
              (t2.BaseType = btwidechar) or
              (t2.BaseType = btPWideChar) or
              {$ENDIF}
              (t2.BaseType = btPchar) or
              (t2.BaseType = btChar) or
              (isIntRealType(t2.BaseType))) then
              Result := t1
            else
            if ((t2.BaseType = btVariant) or (t2.BaseType = btNotificationVariant)) and (
              ((t1.BaseType = btVariant) or (t1.BaseType = btNotificationVariant)) or
              (t1.BaseType = btString) or
              {$IFNDEF PS_NOWIDESTRING}
              (t1.BaseType = btUnicodestring) or
              (t1.BaseType = btwideString) or
              (t1.BaseType = btwidechar) or
              (t1.BaseType = btPWideChar) or
              {$ENDIF}
              (t1.BaseType = btPchar) or
              (t1.BaseType = btChar) or
              (isIntRealType(t1.BaseType))) then
              Result := t2
            else if ((t1.BaseType = btSet) and (t2.BaseType = btSet)) and (t1 = t2) then
              Result := t1
            // Allow `WT := wtTrunk + 3`
            else if (t1.BaseType = btEnum) and IsIntType(t2.BaseType) then
              Result := t1
            else if (t2.BaseType = btEnum) and IsIntType(t1.BaseType) then
              Result := t2
            else if IsIntType(t1.BaseType) and IsIntType(t2.BaseType) then
              Result := IntResultType(t1, t2, p1, p2, Cmd)
            else if IsIntRealType(t1.BaseType) and
              IsIntRealType(t2.BaseType) then
            begin
              Result := RealResultType(t1, t2, p1, p2);
            end
            else if (t1.basetype = btSet) and (t2.Name = 'TVARIANTARRAY') then
              Result := t1
            else if (t2.basetype = btSet) and (t1.Name = 'TVARIANTARRAY') then
              Result := t2
            else if (t1.BaseType in [btAnsiString, btAnsiChar, btPAnsiChar]) and
              ((t2.BaseType in [btAnsiString, btAnsiChar, btPAnsiChar]) or IsIntType(t2.BaseType)) then
              Result := at2ut(FindBaseType(btAnsiString))
            else if ((t1.BaseType = btPchar) or(t1.BaseType = btString) or (t1.BaseType = btChar)) and ((t2.BaseType = btPchar) or(t2.BaseType = btString) or (t2.BaseType = btChar) or IsIntType(t2.BaseType)) then
              Result := at2ut(FindBaseType(btString))
            {$IFNDEF PS_NOWIDESTRING}
            else if (t1.BaseType in [btString, btChar, btPchar, btPWideChar, btWideString, btWideChar, btUnicodeString, btAnsiString, btAnsiChar, btPAnsiChar]) and
            ((t2.BaseType in [btString, btChar, btPchar, btPWideChar, btWideString, btWideChar, btUnicodeString, btAnsiString, btAnsiChar, btPAnsiChar]) or IsIntType(t2.BaseType)) then
              Result := at2ut(FindBaseType(btUnicodeString))
            {$ENDIF !PS_NOWIDESTRING}
            ;
          end;

        otSub, otMul, otIntDiv, otDiv: { -  * / }
          begin
            if ((t1.BaseType = btVariant) or (t1.BaseType = btNotificationVariant)) and (
              ((t2.BaseType = btVariant) or (t2.BaseType = btNotificationVariant)) or
              (isIntRealType(t2.BaseType))) then
            begin
              Result := t1;
            end
            else if ((t1.BaseType = btSet) and (t2.BaseType = btSet)) and (t1 = t2) and ((cmd = otSub) or (cmd = otMul))  then
              Result := t1
            else if (t1.basetype = btSet) and (t2.Name = 'TVARIANTARRAY') and ((cmd = otSub) or (cmd = otMul)) then
              Result := t1
            else if (t2.basetype = btSet) and (t1.Name = 'TVARIANTARRAY') and ((cmd = otSub) or (cmd = otMul)) then
              Result := t2
            else
            if ((t2.BaseType = btVariant) or (t2.BaseType = btNotificationVariant)) and (
              ((t1.BaseType = btVariant) or (t1.BaseType = btNotificationVariant)) or
              (isIntRealType(t1.BaseType))) then
            begin
              Result := t2;
            end
            else if IsIntType(t1.BaseType) and IsIntType(t2.BaseType) then begin
              Result := IntResultType(t1, t2, p1, p2, Cmd);
{$IFDEF PS_DELPHIDIV}
              if Cmd = otDiv then
                result := FindBaseType(btExtended);
{$ENDIF}
            end else if IsIntRealType(t1.BaseType) and
              IsIntRealType(t2.BaseType) then
            begin
              Result := RealResultType(t1, t2, p1, p2);
{$IFDEF PS_DELPHIDIV}
              if Cmd = otIntDiv then //intdiv only works
                result := nil;
{$ENDIF}
            end
            // Allow `WT := wtFish - 3`
            else if (Cmd = otSub) and (t1.BaseType = btEnum) and IsIntType(t2.BaseType) then
              Result := t1
            else if (Cmd = otSub) and (t2.BaseType = btEnum) and IsIntType(t1.BaseType) then
              Result := t2
            else
              Result := nil;
          end;
        otAnd, otOr, otXor: {and,or,xor}
          begin
            if ((t1.BaseType = btVariant) or (t1.BaseType = btNotificationVariant)) and (
              ((t2.BaseType = btVariant) or (t2.BaseType = btNotificationVariant)) or
              (isIntType(t2.BaseType))) then
              Result := t1
            else
            if ((t2.BaseType = btVariant) or (t2.BaseType = btNotificationVariant)) and (
              ((t1.BaseType = btVariant) or (t1.BaseType = btNotificationVariant)) or
              (isIntType(t1.BaseType))) then
              Result := t2
            else if IsIntType(t1.BaseType) and IsIntType(t2.BaseType) then
              Result := IntResultType(t1, t2, p1, p2, Cmd)
            else if IsBoolean(t1) and IsBoolean(t2) and (t1 <> t2) then
              { two different Boolean types combine by their truths (DoBinCalc): a Boolean, as in Delphi }
              Result := FDefaultBoolType
            else if (IsBoolean(t1)) and ((t2 = t1)  or ((t2.BaseType = btVariant)
              or (t2.BaseType = btNotificationVariant))) then
            begin
              Result := t1;
              if ((p1.ClassType = TPSValueData) or (p2.ClassType = TPSValueData)) then
              begin
                if cmd = otAnd then {and}
                begin
                  if p1.ClassType = TPSValueData then
                  begin
                    if (TPSValueData(p1).FData^.tu8 <> 0) then
                    begin
                      with MakeWarning('', ewIsNotNeeded, '"True and"') do
                      if p1.Pos>0 then
                      begin
                        FRow := p1.Row;
                        FCol := p1.Col;
                        FPosition := p1.Pos;
                      end;
                    end else
                    begin
                      with MakeWarning('', ewCalculationAlwaysEvaluatesTo, 'False') do
                      begin
                        FRow := p1.Row;
                        FCol := p1.Col;
                        FPosition := p1.Pos;
                      end;
                    end;
                  end else begin
                    if (TPSValueData(p2).Data.tu8 <> 0) then
                    begin
                      with MakeWarning('', ewIsNotNeeded, '"and True"') do
                      if p2.Pos>0 then
                      begin
                        FRow := p2.Row;
                        FCol := p2.Col;
                        FPosition := p2.Pos;
                      end;
                    end
                    else
                    begin
                      with MakeWarning('', ewCalculationAlwaysEvaluatesTo, 'False') do
                      begin
                        FRow := p2.Row;
                        FCol := p2.Col;
                        FPosition := p2.Pos;
                      end;
                    end;
                  end;
                end else if cmd = otOr then {or}
                begin
                  if p1.ClassType = TPSValueData then
                  begin
                    if (TPSValueData(p1).Data.tu8 <> 0) then
                    begin
                      with MakeWarning('', ewCalculationAlwaysEvaluatesTo, 'True') do
                      begin
                        FRow := p1.Row;
                        FCol := p1.Col;
                        FPosition := p1.Pos;
                      end;
                    end
                    else
                    begin
                      with MakeWarning('', ewIsNotNeeded, '"False or"') do
                      begin
                        FRow := p1.Row;
                        FCol := p1.Col;
                        FPosition := p1.Pos;
                      end;
                    end
                  end else begin
                    if (TPSValueData(p2).Data.tu8 <> 0) then
                    begin
                      with MakeWarning('', ewCalculationAlwaysEvaluatesTo, 'True') do
                      begin
                        FRow := p2.Row;
                        FCol := p2.Col;
                        FPosition := p2.Pos;
                      end;
                    end
                    else
                    begin
                      with MakeWarning('', ewIsNotNeeded, '"or False"') do
                      begin
                        FRow := p2.Row;
                        FCol := p2.Col;
                        FPosition := p2.Pos;
                      end;
                    end
                  end;
                end;
              end;
            end;
          end;
        otMod, otShl, otShr: {mod,shl,shr}
          begin
            if ((t1.BaseType = btVariant) or (t1.BaseType = btNotificationVariant)) and (
              ((t2.BaseType = btVariant) or (t2.BaseType = btNotificationVariant)) or
              (isIntType(t2.BaseType))) then
              Result := t1
            else
            if ((t2.BaseType = btVariant) or (t2.BaseType = btNotificationVariant)) and (
              ((t1.BaseType = btVariant) or (t1.BaseType = btNotificationVariant)) or
              (isIntType(t1.BaseType))) then
              Result := t2
            else if IsIntType(t1.BaseType) and IsIntType(t2.BaseType) then
            begin
              if Cmd = otMod then
                Result := IntResultType(t1, t2, p1, p2, Cmd)
              else { a shift is computed in the left operand's type, the count does not widen it }
                Result := IntResultType(t1, t1, p1, p1, Cmd);
            end;
          end;
        otGreater, otLess, otGreaterEqual, otLessEqual: { >=, <=, >, <}
          begin
            if ((t1.BaseType = btVariant) or (t1.BaseType = btNotificationVariant)) and (
              ((t2.BaseType = btVariant) or (t2.BaseType = btNotificationVariant)) or
              (t2.BaseType = btString) or
              (t2.BaseType = btPchar) or
              (t2.BaseType = btChar) or
              (isIntRealType(t2.BaseType))) then
              Result := FDefaultBoolType
            else if ((t1.BaseType = btSet) and (t2.BaseType = btSet)) and (t1 = t2) and ((cmd = otGreaterEqual) or (cmd = otLessEqual))  then
              Result := FDefaultBoolType
            else
            if ((t2.BaseType = btVariant) or (t2.BaseType = btNotificationVariant)) and (
              ((t1.BaseType = btVariant) or (t1.BaseType = btNotificationVariant)) or
              (t1.BaseType = btString) or
              (t1.BaseType = btPchar) or
              (t1.BaseType = btChar) or
              (isIntRealType(t1.BaseType))) then
              Result := FDefaultBoolType
            else if IsIntType(t1.BaseType) and IsIntType(t2.BaseType) then
              Result := FDefaultBoolType
            else if IsIntRealType(t1.BaseType) and
              IsIntRealType(t2.BaseType) then
              Result := FDefaultBoolType
            else if (t1.BaseType = btEnum) and (t2.BaseType = btEnum) and (t1 = t2) then
              Result := FDefaultBoolType
            else if
            IsStringOrCharType(t1.BaseType) and IsStringType(t2.BaseType) or
            IsStringOrCharType(t2.BaseType) and IsStringType(t1.BaseType) or
            IsCharType(t1.BaseType) and IsCharType(t2.BaseType) then
              Result := FDefaultBoolType
            else if ((t1.BaseType = btVariant) or (t1.BaseType = btNotificationVariant)) or ((t2.BaseType = btVariant) or (t2.BaseType = btNotificationVariant)) then
              Result := FDefaultBoolType
            else if (t1.BaseType = btEnum) and (t1 = t2) then
              Result := FDefaultBoolType
            else
              Result := nil;
          end;
        otEqual, otNotEqual: {=, <>}
          begin
            if ((t1.BaseType = btVariant) or (t1.BaseType = btNotificationVariant)) and (
              ((t2.BaseType = btVariant) or (t2.BaseType = btNotificationVariant)) or
              (t2.BaseType = btString) or
              (t2.BaseType = btPchar) or
              (t2.BaseType = btChar) or
              (isIntRealType(t2.BaseType))) then
              Result := FDefaultBoolType
            else if ((t1.BaseType = btSet) and (t2.BaseType = btSet)) and (t1 = t2) then
              Result := FDefaultBoolType
            else
            if ((t2.BaseType = btVariant) or (t2.BaseType = btNotificationVariant)) and (
              ((t1.BaseType = btVariant) or (t1.BaseType = btNotificationVariant)) or
              (t1.BaseType = btString) or
              (t1.BaseType = btPchar) or
              (t1.BaseType = btChar) or
              (isIntRealType(t1.BaseType))) then
              Result := FDefaultBoolType
            else if IsIntType(t1.BaseType) and IsIntType(t2.BaseType) then
              Result := FDefaultBoolType
            else if IsIntRealType(t1.BaseType) and
              IsIntRealType(t2.BaseType) then
              Result := FDefaultBoolType
            else if IsBoolean(t1) and IsBoolean(t2) then
              Result := FDefaultBoolType
            else if
            IsStringOrCharType(t1.BaseType) and IsStringType(t2.BaseType) or
            IsStringOrCharType(t2.BaseType) and IsStringType(t1.BaseType) or
            IsCharType(t1.BaseType) and IsCharType(t2.BaseType) then
              Result := FDefaultBoolType
            else if (t1.basetype = btSet) and (t2.Name = 'TVARIANTARRAY') then
              Result := FDefaultBoolType
            else if (t2.basetype = btSet) and (t1.Name = 'TVARIANTARRAY') then
              Result := FDefaultBoolType
            else if (t1.BaseType = btEnum) and (t1 = t2) then
              Result := FDefaultBoolType
            else if (t1.BaseType = btClass) and (t2.BaseType = btClass) then
              Result := FDefaultBoolType
            else if (t1 = t2) then
              Result := FDefaultBoolType
            else if ((t1.BaseType = btVariant) or (t1.BaseType = btNotificationVariant)) or ((t2.BaseType = btVariant) or (t2.BaseType = btNotificationVariant)) then
              Result := FDefaultBoolType;
          end;
        otIn:
          begin
            if (t2.Name = 'TVARIANTARRAY')  then
              Result := FDefaultBoolType
            else
            if (t2.BaseType = btSet) and ((TPSSetType(t2).SetType = t1) or
              // any char type may be tested against a char set (ord-based at runtime)
              ((t1.BaseType in [btChar, btAnsiChar{$IFNDEF PS_NOWIDESTRING}, btWideChar{$ENDIF}]) and
               (TPSSetType(t2).SetType.BaseType in [btChar, btAnsiChar])) or
              // and any int type against a byte set
              (IsIntType(t1.BaseType) and (TPSSetType(t2).SetType.BaseType = btU8))) then
              Result := FDefaultBoolType;
          end;
        otIs:
          begin
            if t2.BaseType = btType then
              Result := FDefaultBoolType;
          end;
        otAs:
          begin
            if (t2.BaseType = btType) and (p2.ClassType = TPSValueData) then
              Result := at2ut(TPSValueData(p2).Data.ttype);
          end;
      end; // case Cmd
    end; // function GetResultType


    function ReadTerm: TPSValue;
    var
      F1, F2: TPSValue;
//      fType: TPSType;
      F: TPSBinValueOp;
      Token: TPSPasToken;
      Op: TPSBinOperatorType;
    begin
      Result := nil;
      F1 := ReadFactor;
      if F1 = nil then
        Exit;
      while FParser.CurrTokenID in [CSTI_Multiply, CSTI_Divide, CSTII_Div, CSTII_Mod, CSTII_And, CSTII_Shl, CSTII_Shr, CSTII_As] do
      begin
        Token := FParser.CurrTokenID;
        FParser.Next;
        F2 := ReadFactor;
        if f2 = nil then
        begin
          f1.Free;
          Result := nil;
          exit;
        end;
        case Token of
          CSTI_Multiply: Op := otMul;
          CSTI_Divide: Op := otDiv;
          CSTII_div: Op := otIntDiv;
          CSTII_mod: Op := otMod;
          CSTII_and: Op := otAnd;
          CSTII_shl: Op := otShl;
          CSTII_shr: Op := otShr;
          CSTII_As:  Op := otAs;
        else
          Op := otAdd;
        end;
(*        
        if (Op = otAs) and (f2 is TPSValueData) and (TPSValueData(f2).Data.FType.BaseType = btType) then begin
          fType := TPSValueData(f2).Data.ttype;
          f2.Free;
          f2 := TPSUnValueOp.Create;
          TPSUnValueOp(F2).Val1 := f1;
          TPSUnValueOp(F2).SetParserPos(FParser);
          TPSUnValueOp(f2).FType := fType;
          TPSUnValueOp(f2).Operator := otCast;
          f1 := f2;
        end else*) begin
          F := TPSBinValueOp.Create;
          F.SetParserPos(FParser);
          f.Val1 := F1;
          f.Val2 := F2;
          f.Operator := Op;
          f.aType := GetResultType(F1, F2, Op);
          PointerOperands(f);
          if f.aType = nil then
          begin
            MakeError('', ecTypeMismatch, '');
            f.Free;
            Result := nil;
            exit;
          end;
          f1 := f;
        end;
      end;
      Result := F1;
    end;  // ReadTerm

    function ReadSimpleExpression: TPSValue;
    var
      F1, F2: TPSValue;
      F: TPSBinValueOp;
      Token: TPSPasToken;
      Op: TPSBinOperatorType;
    begin
      Result := nil;
      F1 := ReadTerm;
      if F1 = nil then
        Exit;
      while FParser.CurrTokenID in [CSTI_Plus, CSTI_Minus, CSTII_Or, CSTII_Xor] do
      begin
        Token := FParser.CurrTokenID;
        FParser.Next;
        F2 := ReadTerm;
        if f2 = nil then
        begin
          f1.Free;
          exit;
        end;
        case Token of
          CSTI_Plus: Op := otAdd;
          CSTI_Minus: Op := otSub;
          CSTII_or: Op := otOr;
          CSTII_xor: Op := otXor;
        else
          Op := otAdd;
        end;
        F := TPSBinValueOp.Create;
        F.SetParserPos(FParser);
        f.Val1 := F1;
        f.Val2 := F2;
        f.Operator := Op;
        f.aType := GetResultType(F1, F2, Op);
          PointerOperands(f);
        if f.aType = nil then
        begin
          MakeError('', ecTypeMismatch, '');
          f.Free;
          exit;
        end;
        f1 := f;
      end;
      Result := F1;
    end;  // ReadSimpleExpression

    function ReadExpression: TPSValue;
    var
      F1, F2: TPSValue;
      F: TPSBinValueOp;
      Token: TPSPasToken;
      Op: TPSBinOperatorType;
    begin
      Result := nil;
      F1 := ReadSimpleExpression;
      if F1 = nil then
        Exit;
      while FParser.CurrTokenID in [ CSTI_GreaterEqual, CSTI_LessEqual, CSTI_Greater, CSTI_Less, CSTI_Equal, CSTI_NotEqual, CSTII_in, CSTII_is] do
      begin
        Token := FParser.CurrTokenID;
        FParser.Next;
        F2 := ReadSimpleExpression;
        if f2 = nil then
        begin
          f1.Free;
          exit;
        end;
        case Token of
          CSTI_GreaterEqual: Op := otGreaterEqual;
          CSTI_LessEqual: Op := otLessEqual;
          CSTI_Greater: Op := otGreater;
          CSTI_Less: Op := otLess;
          CSTI_Equal: Op := otEqual;
          CSTI_NotEqual: Op := otNotEqual;
          CSTII_in: Op := otIn;
          CSTII_is: Op := otIs;
        else
          Op := otAdd;
        end;
        F := TPSBinValueOp.Create;
        F.SetParserPos(FParser);
        f.Val1 := F1;
        f.Val2 := F2;
        f.Operator := Op;
        f.aType := GetResultType(F1, F2, Op);
          PointerOperands(f);
        if f.aType = nil then
        begin
          MakeError('', ecTypeMismatch, '');
          f.Free;
          exit;
        end;
        f1 := f;
      end;
      Result := F1;
    end;  // ReadExpression

    function TryEvalConst(var P: TPSValue): Boolean;
    var
      preplace: TPSValue;
      lFits: Boolean;
      lCur: Currency;
      lCurType: TPSType;
    begin
      Result := False;
      if p is TPSBinValueOp then
      begin
        if not (TryEvalConst(TPSBinValueOp(p).FVal1) and TryEvalConst(TPSBinValueOp(p).FVal2)) then
          exit;
        if (TPSBinValueOp(p).FVal1.ClassType = TPSValueData) and (TPSBinValueOp(p).FVal2.ClassType = TPSValueData) then
        begin
          { a real literal added to a Currency or taken from one is a Currency
            first when that holds it exactly, as Delphi takes it }
          if (TPSBinValueOp(p).Operator in [otAdd, otSub]) and
            (TPSValueData(TPSBinValueOp(p).Val1).Data.FType.BaseType = btCurrency) and
            _ExactCurrencyLiteral(TPSBinValueOp(p).Val2, lCur) then
          begin
            lCurType := TPSValueData(TPSBinValueOp(p).Val1).Data.FType;
            DisposeVariant(TPSValueData(TPSBinValueOp(p).Val2).Data);
            TPSValueData(TPSBinValueOp(p).Val2).Data := NewVariant(lCurType);
            TPSValueData(TPSBinValueOp(p).Val2).Data.tcurrency := lCur;
          end;
          if not PreCalc(True, 0, TPSValueData(TPSBinValueOp(p).Val1).Data, 0, TPSValueData(TPSBinValueOp(p).Val2).Data, TPSBinValueOp(p).Operator, p.Pos, p.Row, p.Col) then
            exit;
          preplace := TPSValueData.Create;
          preplace.Pos := p.Pos;
          preplace.Row := p.Row;
          preplace.Col := p.Col;
          TPSValueData(preplace).Data := TPSValueData(TPSBinValueOp(p).Val1).Data;
          TPSValueData(TPSBinValueOp(p).Val1).Data := nil;
          p.Free;
          p := preplace;
        end;
      end else if p is TPSUnValueOp then
      begin
        if not TryEvalConst(TPSUnValueOp(p).FVal1) then
          exit;
        if TPSUnValueOp(p).FVal1.ClassType = TPSValueData then
        begin
          case TPSUnValueOp(p).Operator of
            otNot:
              begin
                case TPSValueData(TPSUnValueOp(p).FVal1).Data^.FType.BaseType of
                  btEnum:
                    begin
                      if IsBoolean(TPSValueData(TPSUnValueOp(p).FVal1).Data^.FType) then
                      begin
                        { the whole value is tested, as the run time does (DoBooleanNot): `not ByteBool(2)` is False }
                        TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu32 := Ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu32 = 0);
                      end else
                      begin
                        MakeError('', ecTypeMismatch, '');
                        exit;
                      end;
                    end;
                  { computed as an Integer, as Delphi does a constant: not Byte(1) is -2 }
                  btU8:
                    begin
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32 := not Longint(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu8);
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.FType := at2ut(FindBaseType(btS32));
                    end;
                  btU16:
                    begin
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32 := not Longint(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu16);
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.FType := at2ut(FindBaseType(btS32));
                    end;
                  btU32: TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu32 := not TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu32;
                  bts8: TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts8 := not TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts8;
                  bts16: TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts16 := not TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts16;
                  bts32: TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32 := not TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32;
                  {$IFNDEF PS_NOINT64}
                  bts64: TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64 := not TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64;
                  {$ENDIF}
                  {$IFNDEF PS_NOUINT64}
                  btu64: TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64 := not TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64;
                  {$ENDIF}
                else
                  begin
                    MakeError('', ecTypeMismatch, '');
                    exit;
                  end;
                end;
                preplace := TPSUnValueOp(p).Val1;
                TPSUnValueOp(p).Val1 := nil;
                p.Free;
                p := preplace;
              end;
            otMinus:
              begin
                case TPSValueData(TPSUnValueOp(p).FVal1).Data^.FType.BaseType of
                  { a negated unsigned constant is signed, as in Delphi and as the run time computes a negated
                    variable into a wider destination: -Byte(1) is -1, not 255 }
                  btU8:
                    begin
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32 := -Longint(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu8);
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.FType := at2ut(FindBaseType(bts32));
                    end;
                  btU16:
                    begin
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32 := -Longint(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu16);
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.FType := at2ut(FindBaseType(bts32));
                    end;
                  {$IFNDEF PS_NOINT64}
                  btU32:
                    begin
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64 := -Int64(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu32);
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.FType := at2ut(FindBaseType(bts64));
                    end;
                  {$ELSE}
                  btU32: TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu32 := -TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu32;
                  {$ENDIF}
                  { a negated ShortInt or SmallInt constant is an Integer, as in Delphi: -ShortInt(-128) is 128 }
                  bts8:
                    begin
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32 := -Longint(TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts8);
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.FType := at2ut(FindBaseType(bts32));
                    end;
                  bts16:
                    begin
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32 := -Longint(TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts16);
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.FType := at2ut(FindBaseType(bts32));
                    end;
                  { the negation of the least Integer or Int64 is past the range: refused, as Delphi refuses
                    it -- it wrapped to itself }
                  bts32:
                    begin
                      if TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32 = Low(Longint) then
                      begin
                        MakeError('', ecCustomError, tbtstring(RPS_ConstantOverflow));
                        Result := False;
                        exit;
                      end;
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32 := -TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32;
                    end;
                  {$IFNDEF PS_NOINT64}
                  bts64:
                    begin
                      if TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64 = Low(Int64) then
                      begin
                        MakeError('', ecCustomError, tbtstring(RPS_ConstantOverflow));
                        Result := False;
                        exit;
                      end;
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64 := -TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64;
                    end;
                  {$ENDIF}
                  {$IFNDEF PS_NOUINT64}
                  { the negation of a UInt64 other than 0 is below the range: refused, as
                    Delphi refuses it -- it wrapped; the negation of 0 is 0 }
                  btU64:
                    begin
                      if TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64 <> 0 then
                      begin
                        MakeError('', ecCustomError, tbtstring(RPS_ConstantOverflow));
                        Result := False;
                        exit;
                      end;
                    end;
                  {$ENDIF}
                  btSingle: TPSValueData(TPSUnValueOp(p).FVal1).Data^.tsingle := -TPSValueData(TPSUnValueOp(p).FVal1).Data^.tsingle;
                  btDouble: TPSValueData(TPSUnValueOp(p).FVal1).Data^.tdouble := -TPSValueData(TPSUnValueOp(p).FVal1).Data^.tdouble;
                  btExtended:
                    begin
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.textended := -TPSValueData(TPSUnValueOp(p).FVal1).Data^.textended;
                      TPSValueData(TPSUnValueOp(p).FVal1).FRealText :=
                        _NegatedRealText(TPSValueData(TPSUnValueOp(p).FVal1).FRealText);
                    end;
                  btCurrency:
                    begin
                      { the negation of the minimum, which only a host's constant can hold, is past the
                        range: refused, as a binary operation past the range is }
                      if PInt64(@TPSValueData(TPSUnValueOp(p).FVal1).Data^.tcurrency)^ = Low(Int64) then
                      begin
                        MakeError('', ecCustomError, tbtstring(RPS_ConstantOverflow));
                        Result := False;
                        exit;
                      end;
                      TPSValueData(TPSUnValueOp(p).FVal1).Data^.tcurrency := -TPSValueData(TPSUnValueOp(p).FVal1).Data^.tcurrency;
                    end;
                else
                  begin
                    MakeError('', ecTypeMismatch, '');
                    exit;
                  end;
                end;
                preplace := TPSUnValueOp(p).Val1;
                TPSUnValueOp(p).Val1 := nil;
                p.Free;
                p := preplace;
              end;
            otCast:
              begin
                preplace := TPSValueData.Create;
                preplace.Pos := p.Pos;
                preplace.Row := p.Row;
                preplace.Col := p.Col;
                TPSValueData(preplace).Data := NewVariant(TPSUnValueOp(p).FType);
                case TPSUnValueOp(p).FType.BaseType of
                  btU8:
                    begin
                      case TPSValueData(TPSUnValueOp(p).FVal1).Data.Ftype.basetype of
                        btchar: TPSValueData(preplace).Data.tu8 := ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tchar);
                        {$IFNDEF PS_NOWIDESTRING}
                        btwidechar: TPSValueData(preplace).Data.tu8 := ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.twidechar);
                        {$ENDIF}
                        btU8: TPSValueData(preplace).Data.tu8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu8;
                        btS8: TPSValueData(preplace).Data.tu8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS8;
                        btU16: TPSValueData(preplace).Data.tu8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu16;
                        btS16: TPSValueData(preplace).Data.tu8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS16;
                        btU32: TPSValueData(preplace).Data.tu8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tU32;
                        btEnum: TPSValueData(preplace).Data.tu8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32;
                        btS32: TPSValueData(preplace).Data.tu8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS32;
                        {$IFNDEF PS_NOINT64}
                        btS64: TPSValueData(preplace).Data.tu8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64;
                        {$ENDIF}
                        {$IFNDEF PS_NOUINT64}
                        btU64: TPSValueData(preplace).Data.tu8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64;
                        {$ENDIF}
                      else
                        begin
                          MakeError('', ecTypeMismatch, '');
                          preplace.Free;
                          exit;
                        end;
                      end;
                    end;
                  btS8:
                    begin
                      case TPSValueData(TPSUnValueOp(p).FVal1).Data.Ftype.basetype of
                        btchar: TPSValueData(preplace).Data.ts8 := ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tchar);
                        {$IFNDEF PS_NOWIDESTRING}
                        btwidechar: TPSValueData(preplace).Data.ts8 := ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.twidechar);
                        {$ENDIF}
                        btU8: TPSValueData(preplace).Data.ts8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu8;
                        btS8: TPSValueData(preplace).Data.ts8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS8;
                        btU16: TPSValueData(preplace).Data.ts8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu16;
                        btS16: TPSValueData(preplace).Data.ts8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS16;
                        btU32: TPSValueData(preplace).Data.ts8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tU32;
                        btEnum: TPSValueData(preplace).Data.ts8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32;
                        btS32: TPSValueData(preplace).Data.ts8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS32;
                        {$IFNDEF PS_NOINT64}
                        btS64: TPSValueData(preplace).Data.ts8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64;
                        btU64: TPSValueData(preplace).Data.ts8 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64;
                        {$ENDIF}
                      else
                        begin
                          MakeError('', ecTypeMismatch, '');
                          preplace.Free;
                          exit;
                        end;
                      end;
                    end;
                  btU16:
                    begin
                      case TPSValueData(TPSUnValueOp(p).FVal1).Data.Ftype.basetype of
                        btchar: TPSValueData(preplace).Data.tu16 := ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tchar);
                        {$IFNDEF PS_NOWIDESTRING}
                        btwidechar: TPSValueData(preplace).Data.tu16 := ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.twidechar);
                        {$ENDIF}
                        btU8: TPSValueData(preplace).Data.tu16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu8;
                        btS8: TPSValueData(preplace).Data.tu16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS8;
                        btU16: TPSValueData(preplace).Data.tu16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu16;
                        btS16: TPSValueData(preplace).Data.tu16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS16;
                        btU32: TPSValueData(preplace).Data.tu16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tU32;
                        btEnum: TPSValueData(preplace).Data.tu16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32;
                        btS32: TPSValueData(preplace).Data.tu16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS32;
                        {$IFNDEF PS_NOINT64}
                        btS64: TPSValueData(preplace).Data.tu16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64;
                        {$ENDIF}
                        {$IFNDEF PS_NOUINT64}
                        btU64: TPSValueData(preplace).Data.tu16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64;
                        {$ENDIF}
                      else
                        begin
                          MakeError('', ecTypeMismatch, '');
                          preplace.Free;
                          exit;
                        end;
                      end;
                    end;
                  bts16:
                    begin
                      case TPSValueData(TPSUnValueOp(p).FVal1).Data.Ftype.basetype of
                        btchar: TPSValueData(preplace).Data.ts16 := ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tchar);
                        {$IFNDEF PS_NOWIDESTRING}
                        btwidechar: TPSValueData(preplace).Data.ts16 := ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.twidechar);
                        {$ENDIF}
                        btU8: TPSValueData(preplace).Data.ts16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu8;
                        btS8: TPSValueData(preplace).Data.ts16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS8;
                        btU16: TPSValueData(preplace).Data.tu16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu16;
                        btS16: TPSValueData(preplace).Data.ts16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS16;
                        btU32: TPSValueData(preplace).Data.ts16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tU32;
                        btEnum: TPSValueData(preplace).Data.ts16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32;
                        btS32: TPSValueData(preplace).Data.ts16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS32;
                        {$IFNDEF PS_NOINT64}
                        btS64: TPSValueData(preplace).Data.ts16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64;
                        {$ENDIF}
                        {$IFNDEF PS_NOUINT64}
                        btU64: TPSValueData(preplace).Data.ts16 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64;
                        {$ENDIF}
                      else
                        begin
                          MakeError('', ecTypeMismatch, '');
                          preplace.Free;
                          exit;
                        end;
                      end;
                    end;
                  btEnum, btU32:
                    begin
                      case TPSValueData(TPSUnValueOp(p).FVal1).Data.Ftype.basetype of
                        btchar: TPSValueData(preplace).Data.tu32 := ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tchar);
                        {$IFNDEF PS_NOWIDESTRING}
                        btwidechar: TPSValueData(preplace).Data.tu32 := ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.twidechar);
                        {$ENDIF}
                        btU8: TPSValueData(preplace).Data.tu32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu8;
                        btS8: TPSValueData(preplace).Data.tu32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS8;
                        btU16: TPSValueData(preplace).Data.tu32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu16;
                        btS16: TPSValueData(preplace).Data.tu32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS16;
                        btU32: TPSValueData(preplace).Data.tu32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tU32;
                        btEnum: TPSValueData(preplace).Data.tu32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32;
                        btS32: TPSValueData(preplace).Data.tu32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS32;
                        {$IFNDEF PS_NOINT64}
                        btS64: TPSValueData(preplace).Data.tu32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64;
                        {$ENDIF}
                        {$IFNDEF PS_NOUINT64}
                        btU64: TPSValueData(preplace).Data.tu32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64;
                        {$ENDIF}
                      else
                        begin
                          MakeError('', ecTypeMismatch, '');
                          preplace.Free;
                          Result := False;
                          exit;
                        end;
                      end;
                    end;
                  btS32:
                    begin
                      case TPSValueData(TPSUnValueOp(p).FVal1).Data.Ftype.basetype of
                        btchar: TPSValueData(preplace).Data.ts32 := ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tchar);
                        {$IFNDEF PS_NOWIDESTRING}
                        btwidechar: TPSValueData(preplace).Data.ts32 := ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.twidechar);
                        {$ENDIF}
                        btU8: TPSValueData(preplace).Data.ts32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu8;
                        btS8: TPSValueData(preplace).Data.ts32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS8;
                        btU16: TPSValueData(preplace).Data.ts32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu16;
                        btS16: TPSValueData(preplace).Data.ts32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS16;
                        btU32: TPSValueData(preplace).Data.ts32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tU32;
                        btEnum: TPSValueData(preplace).Data.ts32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32;
                        btS32: TPSValueData(preplace).Data.ts32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS32;
                        {$IFNDEF PS_NOINT64}
                        btS64: TPSValueData(preplace).Data.ts32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64;
                        {$ENDIF}
                        {$IFNDEF PS_NOUINT64}
                        btU64: TPSValueData(preplace).Data.ts32 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64;
                        {$ENDIF}
                      else
                        begin
                          MakeError('', ecTypeMismatch, '');
                          preplace.Free;
                          Result := False;
                          exit;
                        end;
                      end;
                    end;
                  {$IFNDEF PS_NOINT64}
                  btS64:
                    begin
                      case TPSValueData(TPSUnValueOp(p).FVal1).Data.Ftype.basetype of
                        btchar: TPSValueData(preplace).Data.ts64 := ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tchar);
                        {$IFNDEF PS_NOWIDESTRING}
                        btwidechar: TPSValueData(preplace).Data.ts64 := ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.twidechar);
                        {$ENDIF}
                        btU8: TPSValueData(preplace).Data.ts64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu8;
                        btS8: TPSValueData(preplace).Data.ts64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS8;
                        btU16: TPSValueData(preplace).Data.ts64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu16;
                        btS16: TPSValueData(preplace).Data.ts64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS16;
                        btU32: TPSValueData(preplace).Data.ts64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tU32;
                        btEnum: TPSValueData(preplace).Data.ts64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32;
                        btS32: TPSValueData(preplace).Data.ts64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS32;
                        btS64: TPSValueData(preplace).Data.ts64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64;
                        btU64: TPSValueData(preplace).Data.ts64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64;
                      else
                        begin
                          MakeError('', ecTypeMismatch, '');
                          preplace.Free;
                          Result := False;
                          exit;
                        end;
                      end;
                    end;
                  {$ENDIF}
                  {$IFNDEF PS_NOUINT64}
                  btU64:
                    begin
                      case TPSValueData(TPSUnValueOp(p).FVal1).Data.Ftype.basetype of
                        btchar: TPSValueData(preplace).Data.tu64 := ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tchar);
                        {$IFNDEF PS_NOWIDESTRING}
                        btwidechar: TPSValueData(preplace).Data.tu64 := ord(TPSValueData(TPSUnValueOp(p).FVal1).Data^.twidechar);
                        {$ENDIF}
                        btU8: TPSValueData(preplace).Data.tu64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu8;
                        btS8: TPSValueData(preplace).Data.tu64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS8;
                        btU16: TPSValueData(preplace).Data.tu64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu16;
                        btS16: TPSValueData(preplace).Data.tu64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS16;
                        btU32: TPSValueData(preplace).Data.tu64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tU32;
                        btEnum: TPSValueData(preplace).Data.tu64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32;
                        btS32: TPSValueData(preplace).Data.tu64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS32;
                        btS64: TPSValueData(preplace).Data.tu64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64;
                        btU64: TPSValueData(preplace).Data.tu64 := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64;
                      else
                        begin
                          MakeError('', ecTypeMismatch, '');
                          preplace.Free;
                          Result := False;
                          exit;
                        end;
                      end;
                    end;
                  {$ENDIF}
                  btChar, btAnsiChar:
                    begin
                      case TPSValueData(TPSUnValueOp(p).FVal1).Data.Ftype.basetype of
                        btchar, btAnsiChar: TPSValueData(preplace).Data.tchar := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tchar;
                        {$IFNDEF PS_NOWIDESTRING}
                        btwidechar: TPSValueData(preplace).Data.tchar := tbtchar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.twidechar);
                        {$ENDIF}
                        btU8: TPSValueData(preplace).Data.tchar := tbtchar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu8);
                        btS8: TPSValueData(preplace).Data.tchar := tbtchar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS8);
                        btU16: TPSValueData(preplace).Data.tchar := tbtchar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu16);
                        btS16: TPSValueData(preplace).Data.tchar := tbtchar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS16);
                        btU32: TPSValueData(preplace).Data.tchar := tbtchar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tU32);
                        btEnum: TPSValueData(preplace).Data.tchar := tbtchar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32);
                        btS32: TPSValueData(preplace).Data.tchar := tbtchar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS32);
                        {$IFNDEF PS_NOINT64}
                        btS64: TPSValueData(preplace).Data.tchar := tbtchar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64);
                        {$ENDIF}
                        {$IFNDEF PS_NOINT64}
                        btU64: TPSValueData(preplace).Data.tchar := tbtchar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64);
                        {$ENDIF}
                      else
                        begin
                          MakeError('', ecTypeMismatch, '');
                          Result := False;
                          preplace.Free;
                          exit;
                        end;
                      end;
                    end;
                  {$IFNDEF PS_NOWIDESTRING}
                  btWideChar:
                    begin
                      case TPSValueData(TPSUnValueOp(p).FVal1).Data.Ftype.basetype of
                        btchar: TPSValueData(preplace).Data.twidechar := tbtwidechar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tchar);
                        btwidechar: TPSValueData(preplace).Data.twidechar := TPSValueData(TPSUnValueOp(p).FVal1).Data^.twidechar;
                        btU8: TPSValueData(preplace).Data.twidechar := tbtwidechar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu8);
                        btS8: TPSValueData(preplace).Data.twidechar := tbtwidechar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS8);
                        btU16: TPSValueData(preplace).Data.twidechar := tbtwidechar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu16);
                        btS16: TPSValueData(preplace).Data.twidechar := tbtwidechar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS16);
                        btU32: TPSValueData(preplace).Data.twidechar := tbtwidechar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tU32);
                        btEnum: TPSValueData(preplace).Data.twidechar := tbtwidechar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32);
                        btS32: TPSValueData(preplace).Data.twidechar := tbtwidechar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS32);
                        {$IFNDEF PS_NOINT64}
                        btS64: TPSValueData(preplace).Data.twidechar := tbtwidechar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64);
                        {$ENDIF}
                        {$IFNDEF PS_NOUINT64}
                        btU64: TPSValueData(preplace).Data.twidechar := tbtwidechar(TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64);
                        {$ENDIF}
                      else
                        begin
                          MakeError('', ecTypeMismatch, '');
                          Result := False;
                          preplace.Free;
                          exit;
                        end;
                      end;
                    end;
                  {$ENDIF}
                  { Float-to-integer casts are rejected by IsCompatibleType, so the
                    integer destination branches above do not need float sources. }
                  btSingle:
                    begin
                      case TPSValueData(TPSUnValueOp(p).FVal1).Data.Ftype.basetype of
                        btU8: TPSValueData(preplace).Data.tsingle := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu8;
                        btS8: TPSValueData(preplace).Data.tsingle := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS8;
                        btU16: TPSValueData(preplace).Data.tsingle := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu16;
                        btS16: TPSValueData(preplace).Data.tsingle := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS16;
                        btU32: TPSValueData(preplace).Data.tsingle := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tU32;
                        btEnum: TPSValueData(preplace).Data.tsingle := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32;
                        btS32: TPSValueData(preplace).Data.tsingle := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS32;
                        {$IFNDEF PS_NOINT64}
                        btS64: TPSValueData(preplace).Data.tsingle := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64;
                        {$ENDIF}
                        {$IFNDEF PS_NOUINT64}
                        btU64: TPSValueData(preplace).Data.tsingle := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64;
                        {$ENDIF}
                        btSingle: TPSValueData(preplace).Data.tsingle := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tsingle;
                        btDouble: _NarrowToSingle(TPSValueData(preplace).Data.tsingle, TPSValueData(TPSUnValueOp(p).FVal1).Data^.tdouble);
                        btExtended: _NarrowToSingle(TPSValueData(preplace).Data.tsingle, TPSValueData(TPSUnValueOp(p).FVal1).Data^.textended);
                        btCurrency: TPSValueData(preplace).Data.tsingle := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tcurrency;
                      else
                        begin
                          MakeError('', ecTypeMismatch, '');
                          preplace.Free;
                          Result := False;
                          exit;
                        end;
                      end;
                    end;
                  btDouble:
                    begin
                      case TPSValueData(TPSUnValueOp(p).FVal1).Data.Ftype.basetype of
                        btU8: TPSValueData(preplace).Data.tdouble := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu8;
                        btS8: TPSValueData(preplace).Data.tdouble := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS8;
                        btU16: TPSValueData(preplace).Data.tdouble := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu16;
                        btS16: TPSValueData(preplace).Data.tdouble := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS16;
                        btU32: TPSValueData(preplace).Data.tdouble := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tU32;
                        btEnum: TPSValueData(preplace).Data.tdouble := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32;
                        btS32: TPSValueData(preplace).Data.tdouble := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS32;
                        {$IFNDEF PS_NOINT64}
                        btS64: TPSValueData(preplace).Data.tdouble := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64;
                        {$ENDIF}
                        {$IFNDEF PS_NOUINT64}
                        btU64: TPSValueData(preplace).Data.tdouble := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64;
                        {$ENDIF}
                        btSingle: TPSValueData(preplace).Data.tdouble := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tsingle;
                        btDouble: TPSValueData(preplace).Data.tdouble := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tdouble;
                        btExtended: _NarrowToDouble(TPSValueData(preplace).Data.tdouble, TPSValueData(TPSUnValueOp(p).FVal1).Data^.textended);
                        btCurrency: TPSValueData(preplace).Data.tdouble := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tcurrency;
                      else
                        begin
                          MakeError('', ecTypeMismatch, '');
                          preplace.Free;
                          Result := False;
                          exit;
                        end;
                      end;
                    end;
                  btExtended:
                    begin
                      case TPSValueData(TPSUnValueOp(p).FVal1).Data.Ftype.basetype of
                        btU8: TPSValueData(preplace).Data.textended := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu8;
                        btS8: TPSValueData(preplace).Data.textended := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS8;
                        btU16: TPSValueData(preplace).Data.textended := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu16;
                        btS16: TPSValueData(preplace).Data.textended := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS16;
                        btU32: TPSValueData(preplace).Data.textended := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tU32;
                        btEnum: TPSValueData(preplace).Data.textended := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32;
                        btS32: TPSValueData(preplace).Data.textended := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS32;
                        {$IFNDEF PS_NOINT64}
                        btS64: TPSValueData(preplace).Data.textended := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64;
                        {$ENDIF}
                        {$IFNDEF PS_NOUINT64}
                        btU64: TPSValueData(preplace).Data.textended := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64;
                        {$ENDIF}
                        btSingle: TPSValueData(preplace).Data.textended := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tsingle;
                        btDouble: TPSValueData(preplace).Data.textended := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tdouble;
                        btExtended: TPSValueData(preplace).Data.textended := TPSValueData(TPSUnValueOp(p).FVal1).Data^.textended;
                        btCurrency: TPSValueData(preplace).Data.textended := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tcurrency;
                      else
                        begin
                          MakeError('', ecTypeMismatch, '');
                          preplace.Free;
                          Result := False;
                          exit;
                        end;
                      end;
                    end;
                  btCurrency:
                    begin
                      { a value outside the range of Currency is refused, as Delphi refuses it }
                      lFits := True;
                      case TPSValueData(TPSUnValueOp(p).FVal1).Data.Ftype.basetype of
                        btU8: TPSValueData(preplace).Data.tcurrency := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu8;
                        btS8: TPSValueData(preplace).Data.tcurrency := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS8;
                        btU16: TPSValueData(preplace).Data.tcurrency := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu16;
                        btS16: TPSValueData(preplace).Data.tcurrency := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS16;
                        btU32: TPSValueData(preplace).Data.tcurrency := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tU32;
                        btEnum: TPSValueData(preplace).Data.tcurrency := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts32;
                        btS32: TPSValueData(preplace).Data.tcurrency := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tS32;
                        {$IFNDEF PS_NOINT64}
                        btS64:
                          begin
                            lFits := _IntFitsCurrency(TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64);
                            if lFits then
                              TPSValueData(preplace).Data.tcurrency := TPSValueData(TPSUnValueOp(p).FVal1).Data^.ts64;
                          end;
                        {$ENDIF}
                        {$IFNDEF PS_NOUINT64}
                        btU64:
                          begin
                            lFits := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64 <= 922337203685477;
                            if lFits then
                              TPSValueData(preplace).Data.tcurrency := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tu64;
                          end;
                        {$ENDIF}
                        btSingle: lFits := _NarrowToCurrency(TPSValueData(preplace).Data.tcurrency, TPSValueData(TPSUnValueOp(p).FVal1).Data^.tsingle);
                        btDouble: lFits := _NarrowToCurrency(TPSValueData(preplace).Data.tcurrency, TPSValueData(TPSUnValueOp(p).FVal1).Data^.tdouble);
                        btExtended: lFits := _NarrowRealToCurrency(TPSValueData(preplace).Data.tcurrency, TPSValueData(TPSUnValueOp(p).FVal1).Data^.textended, TPSValueData(TPSUnValueOp(p).FVal1).FRealText);
                        btCurrency: TPSValueData(preplace).Data.tcurrency := TPSValueData(TPSUnValueOp(p).FVal1).Data^.tcurrency;
                      else
                        begin
                          MakeError('', ecTypeMismatch, '');
                          preplace.Free;
                          Result := False;
                          exit;
                        end;
                      end;
                      if not lFits then
                      begin
                        MakeError('', ecCustomError, tbtstring(RPS_ConstantOverflow));
                        preplace.Free;
                        Result := False;
                        exit;
                      end;
                    end;
                else
                  begin
                    MakeError('', ecTypeMismatch, '');
                    Result := False;
                    preplace.Free;
                    exit;
                  end;
                end;
                { an enumeration holds only its own size: a cast of a larger value keeps the low bits, as in
                  Delphi and as the run time stores it -- Ord(TEn(256)) of a one-byte enumeration is 0 }
                if (TPSUnValueOp(p).FType.BaseType = btEnum) and
                  (GetTypeCopyLink(TPSUnValueOp(p).FType) is TPSEnumType) then
                begin
                  case TPSEnumType(GetTypeCopyLink(TPSUnValueOp(p).FType)).OrdBaseType of
                    btU8: TPSValueData(preplace).Data.tu32 := TPSValueData(preplace).Data.tu32 and $FF;
                    btS8: TPSValueData(preplace).Data.ts32 := ShortInt(TPSValueData(preplace).Data.tu32 and $FF);
                    btU16: TPSValueData(preplace).Data.tu32 := TPSValueData(preplace).Data.tu32 and $FFFF;
                    btS16: TPSValueData(preplace).Data.ts32 := SmallInt(TPSValueData(preplace).Data.tu32 and $FFFF);
                  end;
                end;
                { a cast to a Boolean type is the truth, as in Delphi, not the low bytes: Boolean(256) is True }
                if IsBoolean(GetTypeCopyLink(TPSUnValueOp(p).FType)) and
                  IsIntType(TPSValueData(TPSUnValueOp(p).FVal1).Data.FType.BaseType) and
                  not _ConstIsZero(TPSValueData(TPSUnValueOp(p).FVal1).Data) and
                  _ConstIsZero(TPSValueData(preplace).Data) then
                  TPSValueData(preplace).Data.tu8 := 1;
                p.Free;
                p := preplace;
              end;
            else
              begin
                MakeError('', ecTypeMismatch, '');
                Result := False;
                exit;
              end;
          end; // case
        end; // if
      end;
      Result := True;
    end;

  var
    Temp, Val: TPSValue;
    vt: TPSVariableType;

begin
    Val := ReadExpression;
    if Val = nil then
    begin
      Result := nil;
      exit;
    end;
    vt := ivtGlobal;
    repeat
      Temp := Val;
      if Val <> nil then CheckFurther(Val, False);
      if Val <> nil then CheckClass(Val, vt, InvalidVal, False);
      if Val <> nil then  CheckExtClass(Val, vt, InvalidVal, False);
if Val <> nil then CheckIntf(Val, vt, InvalidVal, False);
      if Val <> nil then CheckProcCall(Val);
      if Val<> nil then CheckClassArrayProperty(Val, vt, InvalidVal);
    until (Val = nil) or (Temp = Val);

    if not TryEvalConst(Val) then
    begin
      Val.Free;
      Result := nil;
      exit;
    end;
    Result := Val;
  end;

  function ReadParameters(IsProperty: Boolean; Dest: TPSParameters): Boolean;
  var
    sr,cr: TPSPasToken;
  begin
    if IsProperty then
    begin
      sr := CSTI_OpenBlock;
      cr := CSTI_CloseBlock;
    end else begin
      sr := CSTI_OpenRound;
      cr := CSTI_CloseRound;
    end;
    if FParser.CurrTokenId = sr then
    begin
      FParser.Next;
      if FParser.CurrTokenId = cr then
      begin
        FParser.Next;
        Result := True;
        exit;
      end;
    end else
    begin
      result := True;
      exit;
    end;
    repeat
      with Dest.Add do
      begin
        Val := calc(CSTI_CloseRound);
        if Val = nil then
        begin
          result := false;
          exit;
        end;
        Val.SetParserPos(FParser);
      end;
      if FParser.CurrTokenId = cr then
      begin
        FParser.Next;
        Break;
      end;
      if FParser.CurrTokenId <> CSTI_Comma then
      begin
        MakeError('', ecCommaExpected, '');
        Result := false;
        exit;
      end; {if}
      FParser.Next;
    until False;
    Result := true;
  end;

  { a call of a routine returning the type of its string argument (Copy, Trim, the case and padding routines,
    a procedural type declared so) is of that argument's string type from the start, a character's or a
    PChar's a string of its width: typed AnyString, an AnsiString, its result went through an AnsiString
    wherever the call is an operand }
  procedure SetAnyStringResultType(aCall: TPSValueProc);
  var
    lParamIdx: Longint;
    lType: TPSType;
  begin
    if aCall.ResultType = FAnyString then
      for lParamIdx := aCall.Parameters.Count - 1 downto 0 do
        if (aCall.Parameters[lParamIdx].ParamMode <> pmOut) and
          (aCall.Parameters[lParamIdx].ExpectedType = FAnyString) and
          (aCall.Parameters[lParamIdx].Val <> nil) then
        begin
          lType := GetTypeNo(BlockInfo, aCall.Parameters[lParamIdx].Val);
          if lType <> nil then
          begin
            if (lType.BaseType = btChar) or (lType.BaseType = btPChar) then
              lType := at2ut(FindBaseType(btString))
            else if (lType.BaseType = btAnsiChar) or (lType.BaseType = btPAnsiChar) then
              lType := at2ut(FindBaseType(btAnsiString))
            {$IFNDEF PS_NOWIDESTRING}
            else if (lType.BaseType = btWideChar) or (lType.BaseType = btPWideChar) then
              lType := at2ut(FindBaseType(btUnicodeString))
            {$ENDIF};
            if lType.BaseType in [btString, btAnsiString{$IFNDEF PS_NOWIDESTRING}, btWideString, btUnicodeString{$ENDIF}] then
              aCall.ResultType := lType;
          end;
          Break;
        end;
  end;

  { the routine of an overloaded host routine's group that the arguments call,
    as Delphi chooses: each argument costs against its parameter, an exact type
    nothing, an integer constant the less the smaller a type that holds it, an
    integer before a real, a real constant the less the wider the real, a
    character before a string, a Variant the most; the least total wins and a
    tie is ambiguous. aProcNo where it is alone; InvalidVal, with an error,
    where no routine takes the arguments }
  function ChooseOverload(aProcNo: Cardinal; aParams: TPSParameters): Cardinal;
  const
    cNone = -1;

    function NumSize(b: TPSBaseType): Longint;
    begin
      case b of
        btU8, btS8: Result := 1;
        btU16, btS16: Result := 2;
        btU32, btS32, btSingle: Result := 4;
        btExtended: Result := 10;
      else
        Result := 8;
      end;
    end;

    function IsUnsigned(b: TPSBaseType): Boolean;
    begin
      Result := b in [btU8, btU16, btU32{$IFNDEF PS_NOUINT64}, btU64{$ENDIF}];
    end;

    function IsChar(b: TPSBaseType): Boolean;
    begin
      Result := b in [btChar, btAnsiChar{$IFNDEF PS_NOWIDESTRING}, btWideChar{$ENDIF}];
    end;

    { the bytes of a character of a character or string type: the native ones
      are those of the compiler's Char }
    function CharWidth(b: TPSBaseType): Longint;
    begin
      case b of
        btAnsiChar, btAnsiString, btPAnsiChar: Result := 1;
        {$IFNDEF PS_NOWIDESTRING}
        btWideChar, btWideString, btUnicodeString, btPWideChar: Result := 2;
        {$ENDIF}
      else
        Result := SizeOf(tbtChar);
      end;
    end;

    { a character or string into another string type, as Delphi 13.2 and FPC
      choose (measured): one of its own width first, a UnicodeString before a
      WideString, a string of the other width last }
    function StrRank(aFrom, aTo: TPSBaseType): Longint;
    begin
      Result := 0;
      if CharWidth(aFrom) <> CharWidth(aTo) then
        Inc(Result, 3);
      {$IFNDEF PS_NOWIDESTRING}
      if aTo = btWideString then
        Inc(Result);
      {$ENDIF}
    end;

    { every value of aFrom is one of aTo, both integer types }
    function Widens(aFrom, aTo: TPSBaseType): Boolean;
    begin
      if IsUnsigned(aFrom) = IsUnsigned(aTo) then
        Result := NumSize(aTo) >= NumSize(aFrom)
      else
        Result := IsUnsigned(aFrom) and (NumSize(aTo) > NumSize(aFrom));
    end;

    { the integer constant; aHuge for a UInt64 above High(Int64) }
    function ConstInt(aData: PIfRVariant; out aHuge: Boolean): Int64;
    begin
      aHuge := False;
      case aData.FType.BaseType of
        btU8: Result := aData.tU8;
        btS8: Result := aData.tS8;
        btU16: Result := aData.tU16;
        btS16: Result := aData.tS16;
        btU32: Result := aData.tU32;
        btS32: Result := aData.tS32;
      {$IFNDEF PS_NOINT64}
        btS64: Result := aData.tS64;
      {$ENDIF}
      {$IFNDEF PS_NOUINT64}
        btU64:
          begin
            Result := Int64(aData.tU64);
            aHuge := Result < 0;
          end;
      {$ENDIF}
      else
        Result := 0;
      end;
    end;

    function Holds(const aValue: Int64; aHuge: Boolean; aTo: TPSBaseType): Boolean;
    begin
      if aHuge then
        Result := aTo = btU64
      else
        case aTo of
          btU8: Result := (aValue >= 0) and (aValue <= 255);
          btS8: Result := (aValue >= -128) and (aValue <= 127);
          btU16: Result := (aValue >= 0) and (aValue <= 65535);
          btS16: Result := (aValue >= -32768) and (aValue <= 32767);
          btU32: Result := (aValue >= 0) and (aValue <= High(Cardinal));
          btS32: Result := (aValue >= Low(Longint)) and (aValue <= High(Longint));
          btU64: Result := aValue >= 0;
        else
          Result := True;
        end;
    end;

    function ValCost(lTo: TPSType; aVal: TPSValue): Longint; forward;

    { the element type of an array type; nil for array of const and for no array }
    function ElemOf(aType: TPSType): TPSType;
    begin
      Result := nil;
      if (aType is TPSArrayType) and (TPSArrayType(aType).ArrayTypeNo <> nil) then
        Result := GetTypeCopyLink(TPSArrayType(aType).ArrayTypeNo);
    end;

    { an array constructor into an open array parameter costs what its dearest element does into the element
      type, as Delphi chooses: MinValue([1.0, 2.0]) is the Extended overload's, MinValue([1, 2]) the Integer's;
      with a real among them, an integer constant counts as a real too: [1, 2.5] is Extended's, as in Delphi }
    function ArrayCost(aTo: TPSType; aVal: TPSValueArray): Longint;
    var
      lElem, lT: TPSType;
      i: Cardinal;
      lCost: Longint;
      lReal: Boolean;
    begin
      Result := 10;
      lElem := ElemOf(aTo);
      if (lElem = nil) or (lElem.BaseType in [btVariant, btNotificationVariant]) or (aVal.Count = 0) then
        exit;
      lReal := False;
      for i := 0 to aVal.Count - 1 do
        if aVal.Item[i] is TPSValueData then
        begin
          lT := GetTypeNo(BlockInfo, aVal.Item[i]);
          if (lT <> nil) and IsRealType(lT.BaseType) then
            lReal := True;
        end;
      for i := 0 to aVal.Count - 1 do
      begin
        lT := nil;
        if aVal.Item[i] is TPSValueData then
          lT := GetTypeNo(BlockInfo, aVal.Item[i]);
        if lReal and (lT <> nil) and IsIntType(lT.BaseType) and IsRealType(lElem.BaseType) then
          lCost := 11 - NumSize(lElem.BaseType)
        else
          lCost := ValCost(lElem, aVal.Item[i]);
        if lCost = cNone then
        begin
          Result := cNone;
          exit;
        end;
        if 10 + lCost > Result then
          Result := 10 + lCost;
      end;
    end;

    function ArgCost(aParam: TPSParameterDecl; aVal: TPSValue): Longint;
    var
      lTo, lFrom: TPSType;
    begin
      Result := cNone;
      lTo := aParam.aType;
      if aParam.Mode <> pmIn then
      begin
        { a variable of the parameter's type }
        if aVal is TPSValueVar then
        begin
          lFrom := GetTypeNo(BlockInfo, aVal);
          if (lTo = nil) or ((lFrom <> nil) and IsSameScriptType(GetTypeCopyLink(lTo), GetTypeCopyLink(lFrom))) then
            Result := 0;
        end;
        exit;
      end;
      Result := ValCost(lTo, aVal);
    end;

    { a set constructor into a set: its elements' types decide, an empty one fits every set (ambiguous where two
      sets take it, as in Delphi) }
    function SetCost(aSet: TPSSetType; aVal: TPSValueArray): Longint;
    var
      i: Longint;
      lElem, lItem: TPSType;
    begin
      Result := 10;
      lElem := aSet.SetType;
      if lElem = nil then
        Exit;
      lElem := GetTypeCopyLink(lElem);
      for i := 0 to Longint(aVal.Count) - 1 do
      begin
        lItem := GetTypeNo(BlockInfo, aVal.Item[i]);
        if lItem = nil then
          Continue;                   { a range: its bounds are told where the set is made }
        lItem := GetTypeCopyLink(lItem);
        if (lItem = lElem) or IsSameScriptType(lItem, lElem) then
          Continue;
        { a value of another enumeration, or a number for an enumeration's set, fits not }
        if (lItem.BaseType = btEnum) or (lElem.BaseType = btEnum) or not IsCompatibleType(lElem, lItem, False) then
        begin
          Result := cNone;
          Exit;
        end;
      end;
    end;

    { a class into a class: the nearer the parameter's class is an ancestor of the argument's, the better (Delphi
      takes GetDesignerForm(Control: TControl) for a TPanel, not GetDesignerForm(APersistent: TPersistent)) }
    function ClassCost(lTo, lFrom: TPSType): Longint;
    var
      c: TPSCompileTimeClass;
      n: Longint;
    begin
      Result := -1;
      if not (lTo is TPSClassType) or not (lFrom is TPSClassType) then
        Exit;
      c := TPSClassType(lFrom).Cl;
      n := 0;
      while (c <> nil) and (n < 19) do
      begin
        if c = TPSClassType(lTo).Cl then
        begin
          Result := 10 + n;
          Exit;
        end;
        c := c.ClassInheritsFrom;
        Inc(n);
      end;
    end;

    function ValCost(lTo: TPSType; aVal: TPSValue): Longint;
    var
      lFrom, lElemTo, lElemFrom: TPSType;
      lToB, lFromB: TPSBaseType;
      lValue: Int64;
      lHuge: Boolean;
    begin
      Result := cNone;
      if lTo = nil then
      begin
        Result := 40;
        exit;
      end;
      lTo := GetTypeCopyLink(lTo);
      lToB := lTo.BaseType;
      if aVal is TPSValueNil then
      begin
        if (lToB in [btClass, btPointer, btProcPtr, btArray, btPChar, btPAnsiChar
          {$IFNDEF PS_NOINTERFACES}, btInterface{$ENDIF}{$IFNDEF PS_NOWIDESTRING}, btPWideChar{$ENDIF}]) or IsScriptPointer(lTo) then
          Result := 10;
        exit;
      end;
      { an array constructor goes into an array or a set, @P into a procedural type }
      if aVal is TPSValueArray then
      begin
        if lToB = btSet then
          Result := SetCost(TPSSetType(lTo), TPSValueArray(aVal))
        else if lToB = btArray then
          Result := ArrayCost(lTo, TPSValueArray(aVal));
        exit;
      end;
      if aVal is TPSValueProcPtr then
      begin
        if lToB = btProcPtr then
          Result := 10;
        exit;
      end;
      lFrom := GetTypeNo(BlockInfo, aVal);
      if lFrom = nil then
        exit;
      lFrom := GetTypeCopyLink(lFrom);
      lFromB := lFrom.BaseType;
      { an array into an open array: its elements' type decides, an exact one first, as in Delphi }
      if (lToB = btArray) and (lFromB in [btArray, btStaticArray]) and not IsSameScriptType(lFrom, lTo) then
      begin
        lElemTo := ElemOf(lTo);
        lElemFrom := ElemOf(lFrom);
        if (lElemTo <> nil) and (lElemFrom <> nil) and ((lElemTo = lElemFrom) or IsSameScriptType(lElemTo, lElemFrom)) then
          Result := 1
        else if IsCompatibleType(lTo, lFrom, False) then
          Result := 30;
        exit;
      end;
      { an integer constant has no type of its own here: it is told below }
      if ((lFrom = lTo) or IsSameScriptType(lFrom, lTo)) and not ((aVal is TPSValueData) and IsIntType(lFromB)) then
        Result := 0
      else if lToB in [btVariant, btNotificationVariant] then
        Result := 60
      else if IsScriptPointer(lTo) <> IsScriptPointer(lFrom) then
      begin
        { a script's Pointer takes a pointer, no number, as in Delphi }
        if IsScriptPointer(lTo) and (lFromB in [btPChar, btPAnsiChar, btClass, btArray{$IFNDEF PS_NOWIDESTRING}, btPWideChar{$ENDIF}]) then
          Result := 30;
      end
      else if IsIntType(lFromB) and IsIntType(lToB) then
      begin
        if aVal is TPSValueData then
        begin
          lValue := ConstInt(TPSValueData(aVal).Data, lHuge);
          if Holds(lValue, lHuge, lToB) then
            Result := 1 + 2 * NumSize(lToB) + Ord(IsUnsigned(lToB));
        end else if Widens(lFromB, lToB) then
          Result := 1 + 2 * NumSize(lToB) + Ord(IsUnsigned(lToB))
        else
          Result := 20 + 2 * NumSize(lToB);
      end else if IsIntType(lFromB) and IsRealType(lToB) then
        Result := 40 + NumSize(lToB)
      else if IsRealType(lFromB) and IsRealType(lToB) then
      begin
        if aVal is TPSValueData then
          Result := 11 - NumSize(lToB)
        else if NumSize(lToB) >= NumSize(lFromB) then
          Result := 1 + NumSize(lToB) - NumSize(lFromB)
        else
          Result := 20;
      end else if IsRealType(lFromB) and IsIntType(lToB) then
        Result := cNone
      else if IsChar(lFromB) and IsChar(lToB) then
        Result := 2
      else if IsChar(lFromB) and IsStringType(lToB) then
        Result := 5 + StrRank(lFromB, lToB)
      else if IsStringType(lFromB) and IsStringType(lToB) then
        Result := 2 + StrRank(lFromB, lToB)
      else if IsStringType(lFromB) and IsChar(lToB) then
        Result := cNone
      else if (lFromB = btClass) and (lToB = btClass) and (ClassCost(lTo, lFrom) >= 0) then
        Result := ClassCost(lTo, lFrom)
      else if IsCompatibleType(lTo, lFrom, False) then
        Result := 30;
    end;

    function CallCost(aDecl: TPSParametersDecl): Longint;
    var
      i, lArg, lCost: Longint;
    begin
      Result := 0;
      lArg := 0;
      for i := 0 to aDecl.ParamCount - 1 do
      begin
        while (lArg < Longint(aParams.Count)) and (aParams[lArg].Val = nil) do
          Inc(lArg);
        if lArg >= Longint(aParams.Count) then
        begin
          if not aDecl.Params[i].HasDefault then
          begin
            Result := cNone;
            exit;
          end;
          Continue;
        end;
        lCost := ArgCost(aDecl.Params[i], aParams[lArg].Val);
        if lCost = cNone then
        begin
          Result := cNone;
          exit;
        end;
        Inc(Result, lCost);
        Inc(lArg);
      end;
      while lArg < Longint(aParams.Count) do
      begin
        if aParams[lArg].Val <> nil then
        begin
          Result := cNone;
          exit;
        end;
        Inc(lArg);
      end;
    end;

    function DeclOf(aCand: TObject): TPSParametersDecl;
    begin
      if aCand is TPSRegProc then
        Result := TPSRegProc(aCand).Decl
      else if aCand is TPSDelphiClassItem then
        Result := TPSDelphiClassItem(aCand).Decl
      else
        Result := TPSInternalProcedure(aCand).Decl;
    end;

    { the candidate the arguments call; nil and True where there is but one, so
      that the call is read as ever; False, with an error, where none or a tie.
      A host class's method beats an ancestor's that costs as much (TB.Create(S)
      before TA.Create(S; X: Integer = 0)), as in Delphi 7, 13.2 and FPC
      (measured): MethodGroup lists the nearer class's first; a tie within one
      class is ambiguous there too }
    function PickOverload(aCands: TPSList; const aName: tbtString; out aPick: TObject): Boolean;
    var
      lIdx, lCost, lBestCost: Longint;
      lTie: Boolean;
    begin
      aPick := nil;
      Result := True;
      if aCands.Count < 2 then
        exit;
      lBestCost := cNone;
      lTie := False;
      for lIdx := 0 to aCands.Count - 1 do
      begin
        lCost := CallCost(DeclOf(aCands[lIdx]));
        if lCost = cNone then
          Continue;
        if (aPick = nil) or (lCost < lBestCost) then
        begin
          aPick := aCands[lIdx];
          lBestCost := lCost;
          lTie := False;
        end else if (lCost = lBestCost) and not ((aPick is TPSDelphiClassItem) and
          (TObject(aCands[lIdx]) is TPSDelphiClassItem) and
          (TPSDelphiClassItem(aPick).Owner <> TPSDelphiClassItem(aCands[lIdx]).Owner)) then
          lTie := True;
      end;
      Result := False;
      if aPick = nil then
        MakeError('', ecCustomError, 'There is no overloaded version of ''' + aName +
          ''' that can be called with these arguments')
      else if lTie then
        MakeError('', ecCustomError, 'Ambiguous overloaded call to ''' + aName + '''')
      else
        Result := True;
    end;

    { the parameters of a and b alike: their modes and their types one script type each }
    function SameParams(a, b: TPSParametersDecl): Boolean;
    var
      i: Longint;
    begin
      Result := a.ParamCount = b.ParamCount;
      if Result then
        for i := 0 to a.ParamCount - 1 do
          if (a.Params[i].Mode <> b.Params[i].Mode) or
            not IsSameScriptType(GetTypeCopyLink(a.Params[i].aType), GetTypeCopyLink(b.Params[i].aType)) then
          begin
            Result := False;
            exit;
          end;
    end;

    { the overloads of a host class's method or constructor: its own class's and
      its ancestors', up to the first ancestor's not declared overload, which is
      one of them and hides the rest (TFieldDef.Create(Owner, Name, ...); overload
      leaves TCollectionItem.Create(Collection) callable; measured, Delphi 7 and
      13.2); an ancestor's of the parameters of a nearer one is hidden by it, as in
      Delphi (TStringStream.Create(const ABytes: TBytes) hides TBytesStream's) }
    procedure MethodGroup(aItem: TPSDelphiClassItem; aList: TPSList);
    var
      lCls: TPSCompileTimeClass;
      lIdx, lK: Longint;
      lC: TPSDelphiClassItem;
      lHidden, lLast: Boolean;
    begin
      lCls := aItem.Owner;
      lLast := False;
      while (lCls <> nil) and not lLast do
      begin
        for lIdx := lCls.Count - 1 downto 0 do
        begin
          lC := lCls.Items[lIdx];
          if (lC.ClassType = aItem.ClassType) and (lC.NameHash = aItem.NameHash) and (lC.Name = aItem.Name) then
          begin
            if not lC.Decl.Overload then
            begin
              if lCls = aItem.Owner then
                exit;                        { not overloaded: the method alone }
              lLast := True;
            end;
            lHidden := False;
            for lK := 0 to aList.Count - 1 do
              if (TPSDelphiClassItem(aList[lK]).Owner <> lCls) and
                SameParams(TPSDelphiClassItem(aList[lK]).Decl, lC.Decl) then
              begin
                lHidden := True;
                break;
              end;
            if not lHidden then
              aList.Add(lC);
          end;
        end;
        lCls := lCls.ClassInheritsFrom;
      end;
    end;

  var
    lReg: TPSRegProc;
    lInt: TPSInternalProcedure;
    lCands: TPSList;
    lPick: TObject;
    lIdx: Longint;
    lName: tbtString;
    lAbs: Boolean;
  begin
    Result := aProcNo;
    lCands := TPSList.Create;
    try
      if TPSProcedure(FProcs[aProcNo]).ClassType = TPSInternalProcedure then
      begin
        { a script's routines of the name, declared overload }
        lInt := FProcs[aProcNo];
        lName := lInt.OriginalName;
        for lIdx := 0 to FProcs.Count - 1 do
          if (TPSProcedure(FProcs[lIdx]).ClassType = TPSInternalProcedure) and
            (TPSInternalProcedure(FProcs[lIdx]).Name = lInt.Name) and TPSInternalProcedure(FProcs[lIdx]).Decl.Overload
            {$IFDEF PS_USESSUPPORT} and (TPSInternalProcedure(FProcs[lIdx]).DeclareUnit = lInt.DeclareUnit){$ENDIF} then
            lCands.Add(FProcs[lIdx]);
      end else
      begin
        lReg := TPSExternalProcedure(FProcs[aProcNo]).RegProc;
        if lReg.MethodItem <> nil then
        begin
          lName := TPSDelphiClassItem(lReg.MethodItem).OrgName;
          MethodGroup(TPSDelphiClassItem(lReg.MethodItem), lCands);
        end else
        begin
          lName := lReg.OrgName;
          for lIdx := 0 to FRegProcs.Count - 1 do
            if (TPSRegProc(FRegProcs[lIdx]).NameHash = lReg.NameHash) and (TPSRegProc(FRegProcs[lIdx]).Name = lReg.Name) and
              TPSRegProc(FRegProcs[lIdx]).Decl.Overload
              {$IFDEF PS_USESSUPPORT} and (TPSRegProc(FRegProcs[lIdx]).DeclareUnit = lReg.DeclareUnit){$ENDIF} then
              lCands.Add(FRegProcs[lIdx]);
        end;
      end;
      if not PickOverload(lCands, lName, lPick) then
      begin
        Result := InvalidVal;
        exit;
      end;
    finally
      lCands.Free;
    end;
    if lPick = nil then
      exit;
    if lPick is TPSInternalProcedure then
      Result := Cardinal(FProcs.IndexOf(lPick))
    else if lPick is TPSDelphiClassItemConstructor then
    begin
      { the class the script constructs was checked for abstract methods where the call was read; this is only
        the overload, which an ancestor may declare (TBitmap.Create is TGraphic's): no warning for that one }
      lAbs := TPSDelphiClassItem(lPick).Owner.IsAbstract;
      TPSDelphiClassItem(lPick).Owner.IsAbstract := False;
      try
        TPSDelphiClassItem(lPick).Owner.ClassFunc_Call(IPointer(lPick), Result);
      finally
        TPSDelphiClassItem(lPick).Owner.IsAbstract := lAbs;
      end;
    end
    else if lPick is TPSDelphiClassItem then
      TPSDelphiClassItem(lPick).Owner.Func_Call(TPSDelphiClassItem(lPick), Result)
    else if lPick <> lReg then
    begin
      for lIdx := 0 to FProcs.Count - 1 do
        if (TPSProcedure(FProcs[lIdx]).ClassType = TPSExternalProcedure) and
          (TPSExternalProcedure(FProcs[lIdx]).RegProc = lPick) then
        begin
          Result := lIdx;
          exit;
        end;
      Result := UseRegProc(TPSRegProc(lPick));
    end;
  end;

  function ReadProcParameters(ProcNo: Cardinal; FSelf: TPSValue): TPSValue;
  var
    Decl: TPSParametersDecl;
    lType: TPSType;
    lSetType: TPSType;
  begin
    if TPSProcedure(FProcs[ProcNo]).ClassType = TPSInternalProcedure then
      Decl := TPSInternalProcedure(FProcs[ProcNo]).Decl
    else
      Decl := TPSExternalProcedure(FProcs[ProcNo]).RegProc.Decl;
    UseProc(Decl);
    Result := TPSValueProcNo.Create;
    TPSValueProcNo(Result).ProcNo := ProcNo;
    TPSValueProcNo(Result).ResultType := Decl.Result;
    with TPSValueProcNo(Result) do
    begin
      SetParserPos(FParser);
      Parameters := TPSParameters.Create;
      if FSelf <> nil then
        Parameters.Add;
    end;

    if not ReadParameters(False, TPSValueProc(Result).Parameters) then
    begin
      FSelf.Free;
      Result.Free;
      Result := nil;
      exit;
    end;
    { an overloaded routine, method or constructor: the one the arguments call }
    if Decl.Overload then
    begin
      ProcNo := ChooseOverload(ProcNo, TPSValueProc(Result).Parameters);
      if ProcNo = InvalidVal then
      begin
        FSelf.Free;
        Result.Free;
        Result := nil;
        exit;
      end;
      if TPSProcedure(FProcs[ProcNo]).ClassType = TPSInternalProcedure then
        Decl := TPSInternalProcedure(FProcs[ProcNo]).Decl
      else
        Decl := TPSExternalProcedure(FProcs[ProcNo]).RegProc.Decl;
      UseProc(Decl);
      TPSValueProcNo(Result).ProcNo := ProcNo;
      TPSValueProcNo(Result).ResultType := Decl.Result;
    end;

    if not ValidateParameters(BlockInfo, TPSValueProc(Result).Parameters, Decl) then
    begin
      FSelf.Free;
      Result.Free;
      Result := nil;
      exit;
    end;
    if FSelf <> nil then
    begin
      with TPSValueProcNo(Result).Parameters[0] do
      begin
        Val := FSelf;
        ExpectedType := GetTypeNo(BlockInfo, FSelf);
      end;
    end;
    SetAnyStringResultType(TPSValueProc(Result));
    {$IFNDEF PS_NOINT64}
    { High and Low of a UInt64 are UInt64s, as in Delphi: typed Int64, High's 18446744073709551615 was -1,
      and an expression with Low (Low(u) - u) was computed signed }
    if (TObject(FProcs[ProcNo]) is TPSExternalProcedure) and
      ((TPSExternalProcedure(FProcs[ProcNo]).RegProc = FHighProc) or
      (TPSExternalProcedure(FProcs[ProcNo]).RegProc = FLowProc)) and
      (TPSValueProcNo(Result).Parameters.Count = 1) and (TPSValueProcNo(Result).Parameters[0].Val <> nil) then
    begin
      lType := GetTypeNo(BlockInfo, TPSValueProcNo(Result).Parameters[0].Val);
      if (lType <> nil) and (lType.BaseType = btU64) then
        TPSValueProcNo(Result).ResultType := at2ut(FindBaseType(btU64));
    end;
    {$ENDIF}
    { and of an enumeration, of the type itself or of a value of it, they are a member of it, as in
      Delphi: for e := Low(TE) to High(TE) }
    if (TObject(FProcs[ProcNo]) is TPSExternalProcedure) and
      ((TPSExternalProcedure(FProcs[ProcNo]).RegProc = FHighProc) or
      (TPSExternalProcedure(FProcs[ProcNo]).RegProc = FLowProc)) and
      (TPSValueProcNo(Result).Parameters.Count = 1) and (TPSValueProcNo(Result).Parameters[0].Val <> nil) and
      (_LowHighEnum(GetTypeNo(BlockInfo, TPSValueProcNo(Result).Parameters[0].Val), TPSValueProcNo(Result).Parameters[0].Val) <> nil) then
    begin
      TPSValueProcNo(Result).ResultType := at2ut(_LowHighEnum(GetTypeNo(BlockInfo, TPSValueProcNo(Result).Parameters[0].Val),
        TPSValueProcNo(Result).Parameters[0].Val));
    end;
    {$IFNDEF PS_NOINT64}
    {$ENDIF}
    { a Char goes into a set of a character type only, as in Delphi: the run time tells the sets apart by
      size alone, so Include and Exclude took it into a set of Byte or of an enumeration of 256 members }
    if (TObject(FProcs[ProcNo]) is TPSExternalProcedure) and
      ((TPSExternalProcedure(FProcs[ProcNo]).RegProc = FIncludeProc) or
      (TPSExternalProcedure(FProcs[ProcNo]).RegProc = FExcludeProc)) and
      (TPSValueProcNo(Result).Parameters.Count = 2) and (TPSValueProcNo(Result).Parameters[0].Val <> nil) and
      (TPSValueProcNo(Result).Parameters[1].Val <> nil) then
    begin
      lType := GetTypeNo(BlockInfo, TPSValueProcNo(Result).Parameters[1].Val);
      lSetType := GetTypeNo(BlockInfo, TPSValueProcNo(Result).Parameters[0].Val);
      if lSetType <> nil then
        lSetType := GetTypeCopyLink(lSetType);
      if (lType <> nil) and IsCharType(lType.BaseType) and (lSetType is TPSSetType) and
        ((TPSSetType(lSetType).SetType = nil) or not IsCharType(TPSSetType(lSetType).SetType.BaseType)) then
      begin
        MakeError('', ecTypeMismatch, '');
        Result.Free;
        Result := nil;
        exit;
      end;
    end;
  end;
  {$IFNDEF PS_NOIDISPATCH}

  function ReadIDispatchParameters(const ProcName: tbtString; aVariantType: TPSVariantType; FSelf: TPSValue): TPSValue;
  var
    Par: TPSParameters;
    PropSet: Boolean;
    i: Longint;
    Temp: TPSValue;
  begin
    Par := TPSParameters.Create;
    try
      if not ReadParameters(FParser.CurrTokenID = CSTI_OpenBlock, Par) then
      begin
        FSelf.Free;
        Result := nil;
        exit;
      end;

      if FParser.CurrTokenID = CSTI_Assignment then
      begin
        FParser.Next;
        PropSet := True;
        Temp := calc(CSTI_SemiColon);
        if temp = nil then
        begin
          FSelf.Free;
          Result := nil;
          exit;
        end;
        with par.Add do
        begin
          FValue := Temp;
        end;
      end else
      begin
        PropSet := False;
      end;

      Result := TPSValueProcNo.Create;
      TPSValueProcNo(Result).ResultType := aVariantType;
      with TPSValueProcNo(Result) do
      begin
        SetParserPos(FParser);
        Parameters := TPSParameters.Create;
        if FSelf <> nil then
        begin
          with Parameters.Add do
          begin
            Val := FSelf;
            ExpectedType := aVariantType.GetDynIvokeSelfType(Self);
          end;
          with Parameters.Add do
          begin
            Val := TPSValueData.Create;
            TPSValueData(Val).Data := NewVariant(FDefaultBoolType);
            TPSValueData(Val).Data.tu8 := Ord(PropSet);
            ExpectedType := FDefaultBoolType;
          end;

          with Parameters.Add do
          begin
            Val := TPSValueData.Create;
            TPSValueData(Val).Data := NewVariant(FindBaseType(btString));
            tbtString(TPSValueData(Val).data.tString) := Procname;
            ExpectedType := FindBaseType(btString);
          end;

          with Parameters.Add do
          begin
            val := TPSValueArray.Create;
            ExpectedType := aVariantType.GetDynInvokeParamType(Self);
            temp := Val;
          end;
          for i := 0 to Par.Count -1 do
          begin
            TPSValueArray(Temp).Add(par.Item[i].Val);
            par.Item[i].val := nil;
          end;
        end;
      end;
      TPSValueProcNo(Result).ProcNo := aVariantType.GetDynInvokeProcNo(Self, ProcName, TPSValueProcNo(Result).Parameters);
    finally
      Par.Free;
    end;

  end;

  {$ENDIF}

  function ReadVarParameters(ProcNoVar: TPSValue): TPSValue;
  var
    Decl: TPSParametersDecl;
  begin
    Decl := TPSProceduralType(GetTypeNo(BlockInfo, ProcnoVar)).ProcDef;
    UseProc(Decl);

    Result := TPSValueProcVal.Create;

    with TPSValueProcVal(Result) do
    begin
      ResultType := Decl.Result;
      ProcNo := ProcNoVar;
      Parameters := TPSParameters.Create;
    end;

    if not ReadParameters(False, TPSValueProc(Result).Parameters) then
    begin
      Result.Free;
      Result := nil;
      exit;
    end;

    if not ValidateParameters(BlockInfo, TPSValueProc(Result).Parameters, Decl) then
    begin
      Result.Free;
      Result := nil;
      exit;
    end;
    SetAnyStringResultType(TPSValueProc(Result));
  end;


  function WriteCalculation(InData, OutReg: TPSValue): Boolean;
  var
    lWide, lOutType: TPSType;
    lTruth: TPSBinValueOp;
    lBool: TPSValue;
    lConst: TPSValueData;
    lFits: Boolean;

    { aConst converted to aType when aConst is a real constant, or a 64-bit
      integer one, and aType a Single, Double or Currency narrower than it -- as
      Delphi converts a constant when it compiles: +Inf or -Inf past the range of
      a Single or Double, and aFits False past Currency's; nil when there is
      nothing to convert, or the value does not fit }
    function NarrowedConstant(aConst: TPSValueData; aType: TPSType; out aFits: Boolean): TPSValueData;
    var
      lFrom: TPSBaseType;
    begin
      Result := nil;
      aFits := True;
      lFrom := aConst.Data.FType.BaseType;
      case aType.BaseType of
        btSingle:
          if (lFrom = btDouble) or (lFrom = btExtended) then
          begin
            Result := TPSValueData.Create;
            Result.Data := NewVariant(aType);
            if lFrom = btDouble then
              _NarrowToSingle(Result.Data.tsingle, aConst.Data.tdouble)
            else
              _NarrowToSingle(Result.Data.tsingle, aConst.Data.textended);
          end;
        btDouble:
          if lFrom = btExtended then
          begin
            Result := TPSValueData.Create;
            Result.Data := NewVariant(aType);
            _NarrowToDouble(Result.Data.tdouble, aConst.Data.textended);
          end;
        btCurrency:
          if lFrom in [btSingle, btDouble, btExtended{$IFNDEF PS_NOINT64}, btS64, btU64{$ENDIF}] then
          begin
            Result := TPSValueData.Create;
            Result.Data := NewVariant(aType);
            case lFrom of
              btSingle: aFits := _NarrowToCurrency(Result.Data.tcurrency, aConst.Data.tsingle);
              btDouble: aFits := _NarrowToCurrency(Result.Data.tcurrency, aConst.Data.tdouble);
              btExtended: aFits := _NarrowRealToCurrency(Result.Data.tcurrency, aConst.Data.textended, aConst.FRealText);
              {$IFNDEF PS_NOINT64}
              btS64:
                begin
                  aFits := _IntFitsCurrency(aConst.Data.ts64);
                  if aFits then
                    Result.Data.tcurrency := aConst.Data.ts64;
                end;
              btU64:
                begin
                  aFits := aConst.Data.tu64 <= 922337203685477;
                  if aFits then
                    Result.Data.tcurrency := aConst.Data.tu64;
                end;
              {$ENDIF}
            end;
            if not aFits then
            begin
              Result.Free;
              Result := nil;
            end;
          end;
      end;
    end;

    function CheckOutreg(Where, Outreg: TPSValue; aRoot: Boolean): Boolean;
    var
      i: Longint;
    begin
      Result := False;
      if Outreg is TPSValueReplace
        then Outreg:=TPSValueReplace(Outreg).OldValue;
      if Where is TPSValueVar then begin
        if TPSValueVar(Where).GetRecCount > 0 then result := true;
        if SAmeReg(Where, OutReg) and not aRoot then
          result := true;
      end else
      if Where.ClassType = TPSUnValueOp then
      begin
        if CheckOutReg(TPSUnValueOp(Where).Val1, OutReg, aRoot) then
          Result := True;
      end else if Where.ClassType = TPSBinValueOp then
      begin
        if CheckOutreg(TPSBinValueOp(Where).Val1, OutReg, aRoot) or CheckOutreg(TPSBinValueOp(Where).Val2, OutReg, False) then
          Result := True;
      end else if Where is TPSValueProc then
      begin
        for i := 0 to TPSValueProc(Where).Parameters.Count -1 do
        begin
          if Checkoutreg(TPSValueProc(Where).Parameters[i].Val, Outreg, false) then
          begin
            Result := True;
            break;
          end;
        end;
      end;
    end;
  begin
    if not CheckCompatType(Outreg, InData, True{aEnumAsInt}) then // Check enum as Int for `arr[WT]`
    begin
      MakeError('', ecTypeMismatch, '');
      Result := False;
      exit;
    end;
    if SameReg(OutReg, InData) then
    begin
      Result := True;
      exit;
    end;
    { a ByteBool, WordBool or LongBool value goes into another Boolean type -- a condition, an assignment, a
      parameter -- as its truth, as in Delphi: the run time assigns by size, so the WordBool 256 became the
      Boolean 0 and the LongBool -1 the Boolean 255 }
    lWide := _WideBoolType(InData);
    lOutType := GetTypeNo(BlockInfo, OutReg);
    if lOutType <> nil then
      lOutType := GetTypeCopyLink(lOutType);
    if (lWide <> nil) and (lOutType <> nil) and (lOutType <> lWide) and IsBoolean(lOutType) and
      not ((InData is TPSValueReplace) and not TPSValueReplace(InData).ValuesAllocatedBeforeOutput) then
    begin
      lTruth := _BoolTruth(InData, lWide);
      try
        if lOutType = FDefaultBoolType then
          Result := WriteCalculation(lTruth, OutReg)
        else if PreWriteOutRec(OutReg, nil) then
        begin
          { the destination first, as an assignment prepares it: an index computed there can change the value }
          lBool := AllocStackReg(at2ut(FDefaultBoolType));
          try
            Result := WriteCalculation(lTruth, lBool);
            if Result then
            begin
              BlockWriteByte(BlockInfo, CM_A);
              Result := WriteOutRec(OutReg, False) and WriteOutRec(lBool, True);
            end;
          finally
            lBool.Free;
          end;
          AfterWriteOutRec(OutReg);
        end else
          Result := False;
      finally
        lTruth.Val1 := nil;
        lTruth.Free;
      end;
      exit;
    end;
    { a constant goes into a narrower real or Currency converted now, as Delphi
      converts it; converted when the script ran, past the range it stopped the
      script or stored a wrong Currency }
    if (InData.ClassType = TPSValueData) and (lOutType <> nil) then
    begin
      lConst := NarrowedConstant(TPSValueData(InData), lOutType, lFits);
      if not lFits then
      begin
        MakeError('', ecCustomError, tbtstring(RPS_ConstantOverflow));
        Result := False;
        exit;
      end;
      if lConst <> nil then
      begin
        try
          Result := WriteCalculation(lConst, OutReg);
        finally
          lConst.Free;
        end;
        exit;
      end;
    end;
    if InData is TPSValueProc then
    begin
      Result := _ProcessFunction(TPSValueProc(indata), OutReg)
    end else begin
      if not PreWriteOutRec(OutReg, nil) then
      begin
        Result := False;
        exit;
      end;
      if ((InData is TPSBinValueOp) and not CheckOutReg(InData, OutReg, true)) or (InData is TPSUnValueOp) then
      begin
        if InData is TPSBinValueOp then
        begin
          if not DoBinCalc(TPSBinValueOp(InData), OutReg) then
          begin
            AfterWriteOutRec(OutReg);
            Result := False;
            exit;
          end;
        end else
        begin
          if not DoUnCalc(TPSUnValueOp(InData), OutReg) then
          begin
            AfterWriteOutRec(OutReg);
            Result := False;
            exit;
          end;
        end;
      end else if (InData is TPSBinValueOp) and not CheckOutReg(TPSBinValueOp(InData).Val2, OutReg, false) then
      begin
        if not DoBinCalc(TPSBinValueOp(InData), OutReg) then
        begin
          AfterWriteOutRec(OutReg);
          Result := False;
          exit;
        end;
      end else begin
        if not PreWriteOutRec(InData, GetTypeNo(BlockInfo, OutReg)) then
        begin
          AfterWriteOutRec(OutReg);
          Result := False;
          exit;
        end;
        BlockWriteByte(BlockInfo, CM_A);
        if not (WriteOutRec(OutReg, False) and WriteOutRec(InData, True)) then
        begin
          AfterWriteOutRec(InData);
          AfterWriteOutRec(OutReg);
          Result := False;
          exit;
        end;
        AfterWriteOutRec(InData);
      end;
      AfterWriteOutRec(OutReg);
      Result := True;
    end;
  end; {WriteCalculation}


  function _ProcessFunction(ProcCall: TPSValueProc; ResultRegister: TPSValue): Boolean;
  var
    res: TPSType;
    tmp: TPSParameter;
    resreg: TPSValue;
    l: Longint;
    lOpenTemps: array of TPSValue;
    lHigh: TPSValueData;
    lBound: Longint;

    { the copies var open array parameters are passed through (below): pushed ahead of the result and the
      parameters, so released after them, the last pushed first }
    procedure FreeOpenTemps;
    var
      i: Longint;
    begin
      for i := 0 to Length(lOpenTemps) - 1 do
        if lOpenTemps[i] <> nil then
        begin
          lOpenTemps[i].Free;
          lOpenTemps[i] := nil;
        end;
    end;

    function Cleanup: Boolean;
    var
      i: Longint;
    begin
      for i := 0 to ProcCall.Parameters.Count -1 do
      begin
        if ProcCall.Parameters[i].TempVar <> nil then
          ProcCall.Parameters[i].TempVar.Free;
        ProcCall.Parameters[i].TempVar := nil;
      end;
      if ProcCall is TPSValueProcVal then
        AfterWriteOutRec(TPSValueProcVal(ProcCall).fProcNo);
      if ResReg <> nil then
        AfterWriteOutRec(resreg);
      if ResReg <> nil then
      begin
        if ResReg <> ResultRegister then
        begin
          if ResultRegister <> nil then
          begin
            if not WriteCalculation(ResReg, ResultRegister) then
            begin
              Result := False;
              resreg.Free;
              FreeOpenTemps;
              exit;
            end;
          end;
          resreg.Free;
        end;
      end;
      FreeOpenTemps;
      Result := True;
    end;

  begin
    { High of an enumeration is its last member, a constant, as in Delphi: the run time holds an
      enumeration as an integer of its size and answered that integer's bound }
    if (ProcCall is TPSValueProcNo) and (ProcCall.Parameters.Count = 1) and
      (TObject(FProcs[TPSValueProcNo(ProcCall).ProcNo]) is TPSExternalProcedure) and
      { the built-in itself -- not a routine of that name a host declares, whatever its parameters }
      ((TPSExternalProcedure(FProcs[TPSValueProcNo(ProcCall).ProcNo]).RegProc = FHighProc) or
       (TPSExternalProcedure(FProcs[TPSValueProcNo(ProcCall).ProcNo]).RegProc = FLowProc)) and
      (_LowHighEnum(GetTypeNo(BlockInfo, ProcCall.Parameters[0].Val), ProcCall.Parameters[0].Val) <> nil) then
    begin
      Result := True;
      if ResultRegister <> nil then
      begin
        lHigh := TPSValueData.Create;
        try
          lHigh.Data := NewVariant(ProcCall.ResultType);
          if TPSExternalProcedure(FProcs[TPSValueProcNo(ProcCall).ProcNo]).RegProc = FLowProc then
            lBound := _LowHighEnum(GetTypeNo(BlockInfo, ProcCall.Parameters[0].Val), ProcCall.Parameters[0].Val).LowValue
          else
            lBound := _LowHighEnum(GetTypeNo(BlockInfo, ProcCall.Parameters[0].Val), ProcCall.Parameters[0].Val).HighOrd;
          {$IFNDEF PS_NOINT64}if ProcCall.ResultType.BaseType = btS64 then
            lHigh.Data.ts64 := lBound
          else{$ENDIF}
            lHigh.Data.ts32 := lBound;
          Result := WriteCalculation(lHigh, ResultRegister);
        finally
          lHigh.Free;
        end;
      end;
      exit;
    end;
    Res := ProcCall.ResultType;
    if ProcCall.ResultType = FAnyString then
    begin
      for l := ProcCall.Parameters.Count - 1 downto 0 do
      begin
        Tmp := ProcCall.Parameters[l];
        if (Tmp.ParamMode <> pmOut) and (Tmp.ExpectedType = FAnyString) then
        begin
          Res := GetTypeNo(BlockInfo, tmp.Val);
          { a character or a PChar argument gives a string of its width, as in Delphi: Copy of a Char is a
            string; a property getter typed AnyString is typed only here }
          if (Res <> nil) and ((Res.BaseType = btChar) or (Res.BaseType = btPChar)) then
            Res := at2ut(FindBaseType(btString));
          if (Res <> nil) and ((Res.BaseType = btAnsiChar) or (Res.BaseType = btPAnsiChar)) then
            Res := at2ut(FindBaseType(btAnsiString));
          {$IFNDEF PS_NOWIDESTRING}
          if (Res <> nil) and ((Res.BaseType = btWideChar) or (Res.BaseType = btPWideChar)) then
            Res := at2ut(FindBaseType(btUnicodeString));
          {$ENDIF}
          Break;
        end;
      end;
    end;
    Result := False;
    if (res = nil) and (ResultRegister <> nil) then
    begin
      MakeError('', ecNoResult, '');
      exit;
    end;
    { a var open array parameter's argument goes through a copy of the open array's type, which shares its
      elements and tells the call layer to pass them with their high bound }
    SetLength(lOpenTemps, ProcCall.Parameters.Count);
    for l := ProcCall.Parameters.Count - 1 downto 0 do
    begin
      Tmp := ProcCall.Parameters[l];
      if (Tmp.ParamMode <> pmIn) and (Tmp.ExpectedType <> nil) and
        (Copy(Tmp.ExpectedType.Name, 1, 10) = '!OPENARRAY') then
      begin
        lOpenTemps[l] := AllocStackReg(Tmp.ExpectedType);
        if not PreWriteOutRec(Tmp.FValue, nil) then
        begin
          FreeOpenTemps;
          exit;
        end;
        BlockWriteByte(BlockInfo, CM_A);
        WriteOutRec(lOpenTemps[l], False);
        WriteOutRec(Tmp.FValue, False);
        AfterWriteOutRec(Tmp.FValue);
      end else if (Tmp.ParamMode <> pmIn) and (Tmp.ExpectedType <> nil) and not (Tmp.Val is TPSValueVar) then
      begin
        { a var parameter's value that is no variable, a member's Self (ReadTypeMember), goes through a temporary
          of the parameter's type, which it is written to here, ahead of the result and the parameters }
        lOpenTemps[l] := AllocStackReg(Tmp.ExpectedType);
        if not WriteCalculation(Tmp.Val, lOpenTemps[l]) then
        begin
          FreeOpenTemps;
          exit;
        end;
      end;
    end;
    if (res <> nil)  then
    begin
      if (ResultRegister = nil) or (Res <> GetTypeNo(BlockInfo, ResultRegister)) then
      begin
        resreg := AllocStackReg(res);

      end else resreg := ResultRegister;
    end
    else
      resreg := nil;
    if ResReg <> nil then
    begin
      if not PreWriteOutRec(resreg, nil) then
      begin
        Cleanup;
        exit;
      end;
    end;
    if Proccall is TPSValueProcVal then
    begin
      if not PreWriteOutRec(TPSValueProcVal(ProcCall).fProcNo, nil) then
      begin
        Cleanup;
        exit;
      end;
    end;
    for l := ProcCall.Parameters.Count - 1 downto 0 do
    begin
      Tmp := ProcCall.Parameters[l];
      if (Tmp.ParamMode <> pmIn) and (lOpenTemps[l] <> nil) and (Copy(tmp.ExpectedType.Name, 1, 10) <> '!OPENARRAY') then
      begin
        { the temporary of a value that is no variable (above) }
        tmp.TempVar := AllocPointer(tmp.ExpectedType);
        BlockWriteByte(BlockInfo, cm_sp);
        WriteOutRec(tmp.TempVar, False);
        WriteOutRec(lOpenTemps[l], False);
      end else
      if (Tmp.ParamMode <> pmIn)  then
      begin
        if IsVarInCompatible(GetTypeNo(BlockInfo, tmp.Val), tmp.ExpectedType) and not
          { a var open array parameter takes a dynamic array of its element type, as ValidateParameters checked }
          ((Copy(tmp.ExpectedType.Name, 1, 10) = '!OPENARRAY') and (GetTypeNo(BlockInfo, tmp.Val).BaseType = btArray) and
           IsSameScriptType(TPSArrayType(GetTypeNo(BlockInfo, tmp.Val)).ArrayTypeNo,
             TPSArrayType(tmp.ExpectedType).ArrayTypeNo)) then
        begin
          with MakeError('', ecTypeMismatch, '') do
          begin
            pos := tmp.Val.Pos;
            row := tmp.Val.row;
            col := tmp.Val.col;
          end;
          Cleanup;
          exit;
        end;
        if Copy(tmp.ExpectedType.Name, 1, 10) = '!OPENARRAY' then begin
          tmp.TempVar := AllocPointer(tmp.ExpectedType);
          BlockWriteByte(BlockInfo, cm_sp);
          WriteOutRec(tmp.TempVar, False);
          WriteOutRec(lOpenTemps[l], False);
        end else begin
        tmp.TempVar := AllocPointer(GetTypeNo(BlockInfo, Tmp.FValue));
        if not PreWriteOutRec(Tmp.FValue, nil) then
        begin
          cleanup;
          exit;
        end;
        BlockWriteByte(BlockInfo, cm_sp);
        WriteOutRec(tmp.TempVar, False);
        WriteOutRec(Tmp.FValue, False);
        AfterWriteOutRec(Tmp.FValue);
        end;
      end
      else
      begin
        if Tmp.ExpectedType = nil then
          Tmp.ExpectedType := GetTypeNo(BlockInfo, tmp.Val)
        else if Tmp.ExpectedType = FAnyString then begin
          Tmp.ExpectedType := GetTypeNo(BlockInfo, tmp.Val);
          if (Tmp.ExpectedType = nil) or
            (not IsStringOrCharType(Tmp.ExpectedType.BaseType) and (Tmp.ExpectedType.BaseType <> btVariant) and
            (Tmp.ExpectedType.BaseType <> btPChar)) then
          begin
            MakeError('', ecTypeMismatch, '');
            Cleanup;
            exit;
          end;
          { StringOfChar and Replicate take a character, as in Delphi: a string's first character was
            repeated, and an empty one gave #0 }
          if (FStringOfCharProc <> nil) and (ProcCall is TPSValueProcNo) and
            (TObject(FProcs[TPSValueProcNo(ProcCall).ProcNo]) is TPSExternalProcedure) and
            ((TPSExternalProcedure(FProcs[TPSValueProcNo(ProcCall).ProcNo]).RegProc = FStringOfCharProc) or
            (TPSExternalProcedure(FProcs[TPSValueProcNo(ProcCall).ProcNo]).RegProc = FReplicateProc)) and
            not (Tmp.ExpectedType.BaseType in [btChar, btAnsiChar{$IFNDEF PS_NOWIDESTRING}, btWideChar{$ENDIF}, btVariant]) then
          begin
            MakeError('', ecTypeMismatch, '');
            Cleanup;
            exit;
          end;
          { a character or a PChar goes as a string of its width, as in Delphi: the run time picks the string
            routine by the argument's type, and took a WideChar's ANSI one }
          if (Tmp.ExpectedType.BaseType = btChar) or (Tmp.ExpectedType.BaseType = btPChar) then
            Tmp.ExpectedType := at2ut(FindBaseType(btString))
          else if (Tmp.ExpectedType.BaseType = btAnsiChar) or (Tmp.ExpectedType.BaseType = btPAnsiChar) then
            Tmp.ExpectedType := at2ut(FindBaseType(btAnsiString))
          {$IFNDEF PS_NOWIDESTRING}
          else if (Tmp.ExpectedType.BaseType = btWideChar) or (Tmp.ExpectedType.BaseType = btPWideChar) then
            Tmp.ExpectedType := at2ut(FindBaseType(btUnicodeString))
          {$ENDIF};
        end;
        { an argument of no type (nil) for an untyped parameter: there is nothing to pass }
        if Tmp.ExpectedType = nil then
        begin
          MakeError('', ecTypeMismatch, '');
          Cleanup;
          exit;
        end;
        { a P-char slot owns its text: PChar(s) stays s's own buffer, which the
          callee may write to, as in Delphi }
        Tmp.TempVar := AllocStackReg(Tmp.ExpectedType);
        if not WriteCalculation(Tmp.Val, Tmp.TempVar) then
        begin
          Cleanup;
          exit;
        end;
      end;
    end; {for}
    if res <> nil then
    begin
      BlockWriteByte(BlockInfo, CM_PV);

      if not WriteOutRec(resreg, False) then
      begin
        Cleanup;
        MakeError('', ecInternalError, '00015');
        exit;
      end;
    end;
    if ProcCall is TPSValueProcVal then
    begin
      BlockWriteByte(BlockInfo, Cm_cv);
      WriteOutRec(TPSValueProcVal(ProcCall).ProcNo, True);
    end else begin
      BlockWriteByte(BlockInfo, CM_C);
      BlockWriteLong(BlockInfo, TPSValueProcNo(ProcCall).ProcNo);
    end;
    if res <> nil then
      BlockWriteByte(BlockInfo, CM_PO);
    if not Cleanup then
    begin
      Result := False;
      exit;
    end;
    Result := True;
  end; {ProcessVarFunction}

  { a goto from outside to a label in StartPos..EndPos, and with aOut False one
    from inside to a label outside, as for a try statement (Delphi: E2127); a
    goto out of a loop, a case or a with pops what they pushed (issue #16) }
  function HasInvalidJumps(StartPos, EndPos: Cardinal; aOut: Boolean): Boolean;
  var
    I, J: Longint;
    Ok: LongBool;
    FLabelsInBlock: TIfStringList;
    s: tbtString;
  begin
    FLabelsInBlock := TIfStringList.Create;
    for i := 0 to BlockInfo.Proc.FLabels.Count -1 do
    begin
      s := BlockInfo.Proc.FLabels[I];
      if (Cardinal((@s[1])^) >= StartPos) and (Cardinal((@s[1])^) <= EndPos) then
      begin
        Delete(s, 1, 8);
        FLabelsInBlock.Add(s);
      end;
    end;
    for i := 0 to BlockInfo.Proc.FGotos.Count -1 do
    begin
      s := BlockInfo.Proc.FGotos[I];
      if (Cardinal((@s[1])^) >= StartPos) and (Cardinal((@s[1])^) <= EndPos) then
      begin
        Delete(s, 1, 4);
        s := BlockInfo.Proc.FLabels[Cardinal((@s[1])^)];
        Delete(s,1,8);
        OK := False;
        for J := 0 to FLabelsInBlock.Count -1 do
        begin
          if FLabelsInBlock[J] = s then
          begin
            Ok := True;
            Break;
          end;
        end;
        if not Ok and not aOut then
        begin
          MakeError('', ecInvalidJump, '');
          Result := True;
          FLabelsInBlock.Free;
          exit;
        end;
      end else begin
        Delete(s, 1, 4);
        s := BlockInfo.Proc.FLabels[Cardinal((@s[1])^)];
        Delete(s,1,8);
        OK := True;
        for J := 0 to FLabelsInBlock.Count -1 do
        begin
          if FLabelsInBlock[J] = s then
          begin
            Ok := False;
            Break;
          end;
        end;
        if not Ok then
        begin
          MakeError('', ecInvalidJump, '');
          Result := True;
          FLabelsInBlock.Free;
          exit;
        end;
      end;
    end;
    FLabelsInBlock.Free;
    Result := False;
  end;

  function ProcessFor: Boolean;
    { Process a for x := y to z do }
  var
    VariableVar: TPSValue;
      TempBool,
      InitVal,
      finVal: TPSValue;
    Block: TPSBlockInfo;
    Backwards: Boolean;
    FPos, NPos, EPos, EPos2, RPos, RPos2: Longint;
    OldCO, OldBO: TPSList;
    I: Longint;
		iOldLoopStackDepth: Integer;
		iOldTryCount: Integer;
		iOldExFnlCount: Integer;
    lType, CounterType: TPSType;
    ExitCheckEmitted: Boolean;
    lFinTemp, lInitTemp, lFinOrig: TPSValue;
    lOk: Boolean;

    function CreateForBoundaryValue: TPSValue;
    { Returns High(CounterType) for to-loops or Low(CounterType) for
      downto-loops. Returns nil if the type has no known boundary. }
    begin
      Result := TPSValueData.Create;
      TPSValueData(Result).Data := NewVariant(CounterType);
      case CounterType.BaseType of
        btEnum:
          if Backwards then
            TPSValueData(Result).Data^.ts32 := TPSEnumType(CounterType).LowValue
          else
            TPSValueData(Result).Data^.ts32 := TPSEnumType(CounterType).HighOrd;
        btU8:
          if Backwards then
            TPSValueData(Result).Data^.tu8 := Low(tbtU8)
          else
            TPSValueData(Result).Data^.tu8 := High(tbtU8);
        btS8:
          if Backwards then
            TPSValueData(Result).Data^.ts8 := Low(tbtS8)
          else
            TPSValueData(Result).Data^.ts8 := High(tbtS8);
        btU16:
          if Backwards then
            TPSValueData(Result).Data^.tu16 := Low(tbtU16)
          else
            TPSValueData(Result).Data^.tu16 := High(tbtU16);
        btS16:
          if Backwards then
            TPSValueData(Result).Data^.ts16 := Low(tbtS16)
          else
            TPSValueData(Result).Data^.ts16 := High(tbtS16);
        btU32:
          if Backwards then
            TPSValueData(Result).Data^.tu32 := Low(tbtU32)
          else
            TPSValueData(Result).Data^.tu32 := High(tbtU32);
        btS32:
          if Backwards then
            TPSValueData(Result).Data^.ts32 := Low(tbtS32)
          else
            TPSValueData(Result).Data^.ts32 := High(tbtS32);
        {$IFNDEF PS_NOINT64}
        btS64:
          if Backwards then
            TPSValueData(Result).Data^.ts64 := Low(tbtS64)
          else
            TPSValueData(Result).Data^.ts64 := High(tbtS64);
        {$ENDIF}
        {$IFNDEF PS_NOUINT64}
        btU64:
          if Backwards then
            TPSValueData(Result).Data^.tu64 := Low(tbtU64)
          else
            TPSValueData(Result).Data^.tu64 := {$IFDEF DELPHI2005UP}High(tbtU64){$ELSE}tbtU64(-1){$ENDIF};
        {$ENDIF}
      else
      begin
        Result.Free;
        Result := nil;
      end;
      end;
    end;
    
    function EmitForEntryCheck: Boolean;
    { Emit: if VariableVar <= finVal (or >=) then continue else goto
      end-of-loop. Skips the loop body when the range is empty.
      Does not free finVal. See also EmitForExitCheck. }
    begin
      if not (PreWriteOutRec(VariableVar, nil) and PreWriteOutRec(finVal, nil)) then
      begin
        Result := False;
        Exit;
      end;
      BlockWriteByte(BlockInfo, CM_CO);
      if Backwards then
        BlockWriteByte(BlockInfo, 0) { >= }
      else
        BlockWriteByte(BlockInfo, 1); { <= }
      if not (WriteOutRec(TempBool, False) and WriteOutRec(VariableVar, True) and WriteOutRec(finVal, True)) then
      begin
        Result := False;
        Exit;
      end;
      AfterWriteOutRec(finVal);
      AfterWriteOutRec(VariableVar);
      BlockWriteByte(BlockInfo, Cm_CNG);
      EPos := Length(BlockInfo.Proc.Data);
      BlockWriteLong(BlockInfo, $12345678);
      WriteOutRec(TempBool, False);
      RPos := Length(BlockInfo.Proc.Data);
      Result := True;
    end;

    function EmitForExitCheck: Boolean;
    { Emit: if VariableVar = High(counter type) (or Low for downto) then
      goto end-of-loop. Prevents overflow when cm_inc/cm_dec would wrap
      the counter, without changing non-boundary loop behavior. }
    var
      BoundaryValue: TPSValue;
    begin
      BoundaryValue := CreateForBoundaryValue;
      ExitCheckEmitted := BoundaryValue <> nil;
      if BoundaryValue = nil then
      begin
        Result := True;
        Exit;
      end;
      if not (PreWriteOutRec(VariableVar, nil) and PreWriteOutRec(BoundaryValue, nil)) then
      begin
        BoundaryValue.Free;
        begin Result := False; Exit; end;
      end;
      BlockWriteByte(BlockInfo, CM_CO);
      BlockWriteByte(BlockInfo, 5); { = }
      if not (WriteOutRec(TempBool, False) and WriteOutRec(VariableVar, True) and WriteOutRec(BoundaryValue, True)) then
      begin
        BoundaryValue.Free;
        begin Result := False; Exit; end;
      end;
      AfterWriteOutRec(BoundaryValue);
      AfterWriteOutRec(VariableVar);
      BoundaryValue.Free;
      BlockWriteByte(BlockInfo, Cm_CG);
      EPos2 := Length(BlockInfo.Proc.Data);
      BlockWriteLong(BlockInfo, $12345678);
      WriteOutRec(TempBool, False);
      RPos2 := Length(BlockInfo.Proc.Data);
      Result := True;
    end;

  begin
    Debug_WriteLine(BlockInfo);
    Result := False;
    FParser.Next;
    if FParser.CurrTokenId <> CSTI_Identifier then
    begin
      MakeError('', ecIdentifierExpected, '');
      exit;
    end;
    VariableVar := GetIdentifier(1);
    if VariableVar = nil then
      exit;
    lType := GetTypeNo(BlockInfo, VariableVar);
    if lType = nil then begin
      MakeError('', ecTypeMismatch, '');
      VariableVar.Free;
      exit;
    end;
    CounterType := lType;
    case lType.BaseType of
      btU8, btS8, btU16, btS16, btU32, btS32, {$IFNDEF PS_NOINT64} btS64, {$ENDIF}{$IFNDEF PS_NOUINT64} btU64, {$ENDIF} btVariant, btEnum: ;
    else
      begin
        MakeError('', ecTypeMismatch, '');
        VariableVar.Free;
        exit;
      end;
    end;
    { a call is no variable, as in Delphi: a routine's result taken as the
      counter was a temporary, and the routine was called again at every check }
    if VariableVar is TPSValueProc then
    begin
      MakeError('', ecVariableExpected, '');
      VariableVar.Free;
      exit;
    end;
    if FParser.CurrTokenId <> CSTI_Assignment then
    begin
      MakeError('', ecAssignmentExpected, '');
      VariableVar.Free;
      exit;
    end;
    FParser.Next;
    InitVal := calc(CSTII_DownTo);
    if InitVal = nil then
    begin
      VariableVar.Free;
      exit;
    end;
    if FParser.CurrTokenId = CSTII_To then
      Backwards := False
    else if FParser.CurrTokenId = CSTII_DownTo then
      Backwards := True
    else
    begin
      MakeError('', ecToExpected, '');
      VariableVar.Free;
      InitVal.Free;
      exit;
    end;
    FParser.Next;
    { a non-constant start is computed before the end is read, as in Delphi: reading a field of a function's
      record result in the end calls the function at once }
    lInitTemp := nil;
    if not (InitVal is TPSValueData) then
    begin
      lInitTemp := AllocStackReg(CounterType);
      if not WriteCalculation(InitVal, lInitTemp) then
      begin
        lInitTemp.Free;
        InitVal.Free;
        VariableVar.Free;
        exit;
      end;
    end;
    finVal := calc(CSTII_do);
    if finVal = nil then
    begin
      lInitTemp.Free;
      InitVal.Free;
      VariableVar.Free;
      exit;
    end;
    lType := GetTypeNo(BlockInfo, finVal);
    if lType = nil then begin
      MakeError('', ecTypeMismatch, '');
      finVal.Free;
      lInitTemp.Free;
      InitVal.Free;
      VariableVar.Free;
      exit;
    end;
    case lType.BaseType of
      btVariant, btEnum, btU8, btS8, btU16, btS16, btU32, {$IFNDEF PS_NOINT64} btS64, {$ENDIF}{$IFNDEF PS_NOUINT64} btU64, {$ENDIF} btS32: ;
    else
      begin
        MakeError('', ecTypeMismatch, '');
        finVal.Free;
        lInitTemp.Free;
        InitVal.Free;
        VariableVar.Free;
        exit;
      end;
    end;
    if FParser.CurrTokenId <> CSTII_do then
    begin
      MakeError('', ecDoExpected, '');
      finVal.Free;
      lInitTemp.Free;
      InitVal.Free;
      VariableVar.Free;
      exit;
    end;
    FParser.Next;
    { the start and then the end are computed once, before the counter is set, as in Delphi: the loop
      compared the counter with the end expression itself, so a variable changed in the body moved the end,
      a function was called on every iteration, and the end was computed before the start. The values
      reading the bounds left on the stack (a field of a function's record result) stay there, under the
      temporaries, to the loop's end, and all are freed last first after it }
    lFinTemp := nil;
    lFinOrig := nil;
    if not (finVal is TPSValueData) then
    begin
      lFinTemp := AllocStackReg(lType);
      if not WriteCalculation(finVal, lFinTemp) then
      begin
        lFinTemp.Free;
        finVal.Free;
        lInitTemp.Free;
        InitVal.Free;
        VariableVar.Free;
        exit;
      end;
      lFinOrig := finVal;
      finVal := TPSValueReplace.Create;
      finVal.SetParserPos(FParser);
      TPSValueReplace(finVal).NewValue := lFinTemp;
      TPSValueReplace(finVal).FreeNewValue := False;
    end;
    if lInitTemp <> nil then
      lOk := WriteCalculation(lInitTemp, VariableVar)
    else
      lOk := WriteCalculation(InitVal, VariableVar);
    if not lOk then
    begin
      finVal.Free;
      lFinTemp.Free;
      lFinOrig.Free;
      lInitTemp.Free;
      InitVal.Free;
      VariableVar.Free;
      exit;
    end;
    TempBool := AllocStackReg(at2ut(FDefaultBoolType));
    NPos := Length(BlockInfo.Proc.Data);
    if not EmitForEntryCheck then { sets EPos/RPos for fixup }
    begin
      TempBool.Free;
      finVal.Free;
      lFinTemp.Free;
      lFinOrig.Free;
      lInitTemp.Free;
      InitVal.Free;
      VariableVar.Free;
      exit;
    end;
    OldCO := FContinueOffsets;
    FContinueOffsets := TPSList.Create;
    OldBO := FBreakOffsets;
    FBreakOffsets := TPSList.Create;
    Block := TPSBlockInfo.Create(BlockInfo);
    Block.SubType := tOneLiner;

		iOldLoopStackDepth := FLoopStackDepth;
		FLoopStackDepth := BlockInfo.Proc.ProcVars.Count;
		iOldTryCount := FTryCount;
		FTryCount := 0;
		iOldExFnlCount := FExceptFinallyCount;
    FExceptFinallyCount := 0;

    if not ProcessSub(Block) then
    begin
      Block.Free;
      TempBool.Free;
      finVal.Free;
      lFinTemp.Free;
      lFinOrig.Free;
      lInitTemp.Free;
      InitVal.Free;
      VariableVar.Free;
      FBreakOffsets.Free;
      FContinueOffsets.Free;
      FContinueOffsets := OldCO;
      FBreakOffsets := OldBo;

			FLoopStackDepth := iOldLoopStackDepth;
			FTryCount := iOldTryCount;
      FExceptFinallyCount := iOldExFnlCount;

      exit;
    end;
    Block.Free;
    FPos := Length(BlockInfo.Proc.Data);
    if not EmitForExitCheck then { sets ExitCheckEmitted/EPos2/RPos2 for fixup }
    begin
      TempBool.Free;
      finVal.Free;
      lFinTemp.Free;
      lFinOrig.Free;
      lInitTemp.Free;
      InitVal.Free;
      VariableVar.Free;
      FBreakOffsets.Free;
      FContinueOffsets.Free;
      FContinueOffsets := OldCO;
      FBreakOffsets := OldBo;

			FLoopStackDepth := iOldLoopStackDepth;
			FTryCount := iOldTryCount;
      FExceptFinallyCount := iOldExFnlCount;

			exit;
		end;
		if not PreWriteOutRec(VariableVar, nil) then
		begin
			TempBool.Free;
			finVal.Free;
			lFinTemp.Free;
			lFinOrig.Free;
			lInitTemp.Free;
			InitVal.Free;
			VariableVar.Free;
			FBreakOffsets.Free;
			FContinueOffsets.Free;
			FContinueOffsets := OldCO;
			FBreakOffsets := OldBo;

			FLoopStackDepth := iOldLoopStackDepth;
			FTryCount := iOldTryCount;
      FExceptFinallyCount := iOldExFnlCount;

      exit;
    end;
    if Backwards then
      BlockWriteByte(BlockInfo, cm_dec)
    else
      BlockWriteByte(BlockInfo, cm_inc);
    if not WriteOutRec(VariableVar, False) then
    begin
      TempBool.Free;
      finVal.Free;
      lFinTemp.Free;
      lFinOrig.Free;
      lInitTemp.Free;
      InitVal.Free;
      VariableVar.Free;
      FBreakOffsets.Free;
      FContinueOffsets.Free;
      FContinueOffsets := OldCO;
      FBreakOffsets := OldBo;

			FLoopStackDepth := iOldLoopStackDepth;
			FTryCount := iOldTryCount;
      FExceptFinallyCount := iOldExFnlCount;

      exit;
    end;
    AfterWriteOutRec(VariableVar);
    BlockWriteByte(BlockInfo, Cm_G);
    BlockWriteLong(BlockInfo, Longint(NPos - Length(BlockInfo.Proc.Data) - 4));
    {$ifdef FPC_REQUIRES_PROPER_ALIGNMENT}unaligned{$else}Longint{$endif}(Longint((@BlockInfo.Proc.Data[EPos + 1])^)) := Length(BlockInfo.Proc.Data) - RPos;
    if ExitCheckEmitted then
      {$ifdef FPC_REQUIRES_PROPER_ALIGNMENT}unaligned{$else}Longint{$endif}((@BlockInfo.Proc.Data[EPos2 + 1])^) := Length(BlockInfo.Proc.Data) - RPos2;
    for i := 0 to FBreakOffsets.Count -1 do
    begin
      EPos := IPointer(FBreakOffsets[I]);
      {$ifdef FPC_REQUIRES_PROPER_ALIGNMENT}unaligned{$else}Longint{$endif}(Longint((@BlockInfo.Proc.Data[EPos - 3])^)) := Length(BlockInfo.Proc.Data) - Longint(EPos);
    end;
    for i := 0 to FContinueOffsets.Count -1 do
    begin
      EPos := IPointer(FContinueOffsets[I]);
      {$ifdef FPC_REQUIRES_PROPER_ALIGNMENT}unaligned{$else}Longint{$endif}(Longint((@BlockInfo.Proc.Data[EPos - 3])^)) := Longint(FPos) - Longint(EPos);
    end;
    FBreakOffsets.Free;
    FContinueOffsets.Free;
    FContinueOffsets := OldCO;
    FBreakOffsets := OldBo;

		FLoopStackDepth := iOldLoopStackDepth;
    FTryCount := iOldTryCount;
    FExceptFinallyCount := iOldExFnlCount;

		TempBool.Free;
		finVal.Free;
		lFinTemp.Free;
		lFinOrig.Free;
		lInitTemp.Free;
		InitVal.Free;
		VariableVar.Free;
		if HasInvalidJumps(RPos, Length(BlockInfo.Proc.Data), True) then
    begin
      Result := False;
      exit;
    end;
    Result := True;
  end;

  function ProcessWhile: Boolean;
  var
    vin, vout: TPSValue;
    SPos, EPos, RPos: Cardinal;
    OldCo, OldBO: TPSList;
    I: Longint;
    Block: TPSBlockInfo;

		iOldLoopStackDepth: Integer;
    iOldTryCount: Integer;
    iOldExFnlCount: Integer;

  begin
    Result := False;
    Debug_WriteLine(BlockInfo);
    FParser.Next;
    { the condition's register first, then the condition, inside the loop: a field of a function's record
      result is materialized where the condition is parsed, which was before the loop's start, so the
      condition read the field once }
    vin := AllocStackReg(at2ut(FDefaultBoolType));
    SPos := Length(BlockInfo.Proc.Data); // start position
    vout := calc(CSTII_do);
    if vout = nil then
    begin
      vin.Free;
      exit;
    end;
    if FParser.CurrTokenId <> CSTII_do then
    begin
      vout.Free;
      vin.Free;
      MakeError('', ecDoExpected, '');
      exit;
    end;
    OldCo := FContinueOffsets;
    FContinueOffsets := TPSList.Create;
    OldBO := FBreakOffsets;
    FBreakOffsets := TPSList.Create;
    if not WriteCalculation(vout, vin) then
    begin
      vin.Free;
      vout.Free;
      FBreakOffsets.Free;
      FContinueOffsets.Free;
      FContinueOffsets := OldCO;
      FBreakOffsets := OldBo;
      exit;
    end;
    { the condition's own values go before the jump: the body was compiled without them }
    vout.Free;
    vout := nil;
    FParser.Next; // skip DO
    BlockWriteByte(BlockInfo, Cm_CNG); // only goto if expression is false
    BlockWriteLong(BlockInfo, $12345678);
    EPos := Length(BlockInfo.Proc.Data);
    if not WriteOutRec(vin, False) then
    begin
      MakeError('', ecInternalError, '00017');
      vin.Free;
      vout.Free;
      FBreakOffsets.Free;
      FContinueOffsets.Free;
      FContinueOffsets := OldCO;
      FBreakOffsets := OldBo;
      exit;
    end;
    RPos := Length(BlockInfo.Proc.Data); // loop body start, preserved for HasInvalidJumps
    Block := TPSBlockInfo.Create(BlockInfo);
    Block.SubType := tOneLiner;

    iOldLoopStackDepth := FLoopStackDepth;
    FLoopStackDepth := BlockInfo.Proc.ProcVars.Count;
    iOldTryCount := FTryCount;
    FTryCount := 0;
    iOldExFnlCount := FExceptFinallyCount;
    FExceptFinallyCount := 0;

    if not ProcessSub(Block) then
    begin
      Block.Free;
      vin.Free;
      vout.Free;
      FBreakOffsets.Free;
      FContinueOffsets.Free;
      FContinueOffsets := OldCO;
      FBreakOffsets := OldBo;

      FLoopStackDepth := iOldLoopStackDepth;
			FTryCount := iOldTryCount;
      FExceptFinallyCount := iOldExFnlCount;

      exit;
    end;
    Block.Free;
    Debug_WriteLine(BlockInfo);
    BlockWriteByte(BlockInfo, Cm_G);
    BlockWriteLong(BlockInfo, Longint(SPos) - Length(BlockInfo.Proc.Data) - 4);
    {$ifdef FPC_REQUIRES_PROPER_ALIGNMENT}unaligned{$else}Longint{$endif}(Longint((@BlockInfo.Proc.Data[EPos - 3])^)) := Length(BlockInfo.Proc.Data) - Longint(EPos) - 5;
    for i := 0 to FBreakOffsets.Count -1 do
    begin
      EPos := Cardinal(FBreakOffsets[I]);
      {$ifdef FPC_REQUIRES_PROPER_ALIGNMENT}unaligned{$else}Longint{$endif}(Longint((@BlockInfo.Proc.Data[EPos - 3])^)) := Length(BlockInfo.Proc.Data) - Longint(EPos);
    end;
    for i := 0 to FContinueOffsets.Count -1 do
    begin
      EPos := Cardinal(FContinueOffsets[I]);
      {$ifdef FPC_REQUIRES_PROPER_ALIGNMENT}unaligned{$else}Longint{$endif}(Longint((@BlockInfo.Proc.Data[EPos - 3])^)) := Longint(SPos) - Longint(EPos);
    end;
    FBreakOffsets.Free;
    FContinueOffsets.Free;
    FContinueOffsets := OldCO;
    FBreakOffsets := OldBo;

    FLoopStackDepth := iOldLoopStackDepth;
    FTryCount := iOldTryCount;
    FExceptFinallyCount := iOldExFnlCount;

    vin.Free;
		if HasInvalidJumps(RPos, Length(BlockInfo.Proc.Data), True) then
    begin
      Result := False;
      exit;
    end;
    Result := True;
  end;

  function ProcessRepeat: Boolean;
  var
    vin, vout: TPSValue;
    CPos, SPos, EPos: Cardinal;
    I: Longint;
    OldCo, OldBO: TPSList;
    Block: TPSBlockInfo;

    iOldLoopStackDepth: Integer;
    iOldTryCount: Integer;
    iOldExFnlCount: Integer;

  begin
    Result := False;
    Debug_WriteLine(BlockInfo);
    FParser.Next;
    OldCo := FContinueOffsets;
    FContinueOffsets := TPSList.Create;
    OldBO := FBreakOffsets;
    FBreakOffsets := TPSList.Create;
    vin := AllocStackReg(at2ut(FDefaultBoolType));
    SPos := Length(BlockInfo.Proc.Data);
    Block := TPSBlockInfo.Create(BlockInfo);
    Block.SubType := tRepeat;

    iOldLoopStackDepth := FLoopStackDepth;
    FLoopStackDepth := BlockInfo.Proc.ProcVars.Count;
    iOldTryCount := FTryCount;
    FTryCount := 0;
    iOldExFnlCount := FExceptFinallyCount;
    FExceptFinallyCount := 0;

    if not ProcessSub(Block) then
    begin
      Block.Free;
      FBreakOffsets.Free;
      FContinueOffsets.Free;
      FContinueOffsets := OldCO;
      FBreakOffsets := OldBo;

      FLoopStackDepth := iOldLoopStackDepth;
      FTryCount := iOldTryCount;
      FExceptFinallyCount := iOldExFnlCount;

      vin.Free;
      exit;
    end;
    Block.Free;
    FParser.Next; //cstii_until
    { Continue goes to the condition's own code: a field of a function's record result is materialized where
      the condition is parsed, and Continue went past it }
    CPos := Length(BlockInfo.Proc.Data);
    vout := calc(CSTI_Semicolon);
    if vout = nil then
    begin
      FBreakOffsets.Free;
      FContinueOffsets.Free;
      FContinueOffsets := OldCO;
      FBreakOffsets := OldBo;

      FLoopStackDepth := iOldLoopStackDepth;
      FTryCount := iOldTryCount;
      FExceptFinallyCount := iOldExFnlCount;

      vin.Free;
      exit;
    end;
    if not WriteCalculation(vout, vin) then
    begin
      vin.Free;
      vout.Free;
      FBreakOffsets.Free;
      FContinueOffsets.Free;
      FContinueOffsets := OldCO;
      FBreakOffsets := OldBo;

      FLoopStackDepth := iOldLoopStackDepth;
      FTryCount := iOldTryCount;
      FExceptFinallyCount := iOldExFnlCount;

      exit;
    end;
    { the condition's own values go before the jump back: the body was compiled without them }
    vout.Free;
    vout := nil;
    BlockWriteByte(BlockInfo, Cm_CNG);
    BlockWriteLong(BlockInfo, $12345678);
    EPos := Length(BlockInfo. Proc.Data);
    if not WriteOutRec(vin, False) then
    begin
      MakeError('', ecInternalError, '00016');
      vin.Free;
      vout.Free;
      FBreakOffsets.Free;
      FContinueOffsets.Free;
      FContinueOffsets := OldCO;
      FBreakOffsets := OldBo;

      FLoopStackDepth := iOldLoopStackDepth;
      FTryCount := iOldTryCount;
      FExceptFinallyCount := iOldExFnlCount;

      exit;
    end;
    {$ifdef FPC_REQUIRES_PROPER_ALIGNMENT}unaligned{$else}Longint{$endif}(Longint((@BlockInfo.Proc.Data[EPos - 3])^)) := Longint(SPos) - Length(BlockInfo.Proc.Data);
    for i := 0 to FBreakOffsets.Count -1 do
    begin
      EPos := Cardinal(FBreakOffsets[I]);
      {$ifdef FPC_REQUIRES_PROPER_ALIGNMENT}unaligned{$else}Longint{$endif}(Longint((@BlockInfo.Proc.Data[EPos - 3])^)) := Length(BlockInfo. Proc.Data) - Longint(EPos);
    end;
    for i := 0 to FContinueOffsets.Count -1 do
    begin
      EPos := Cardinal(FContinueOffsets[I]);
      {$ifdef FPC_REQUIRES_PROPER_ALIGNMENT}unaligned{$else}Longint{$endif}(Longint((@BlockInfo.Proc.Data[EPos - 3])^)) := Longint(CPos) - Longint(EPos);
    end;
    FBreakOffsets.Free;
    FContinueOffsets.Free;
    FContinueOffsets := OldCO;
    FBreakOffsets := OldBo;

    FLoopStackDepth := iOldLoopStackDepth;
    FTryCount := iOldTryCount;
    FExceptFinallyCount := iOldExFnlCount;

    vin.Free;
    if HasInvalidJumps(SPos, Length(BlockInfo. Proc.Data), True) then
    begin
      Result := False;
      exit;
    end;
    Result := True;
  end; {ProcessRepeat}

  function ProcessIf: Boolean;
  var
    vout, vin: TPSValue;
    SPos, EPos: Cardinal;
    Block: TPSBlockInfo;
  begin
    Result := False;
    Debug_WriteLine(BlockInfo);
    FParser.Next;
    vout := calc(CSTII_Then);
    if vout = nil then
      exit;
    if FParser.CurrTokenId <> CSTII_Then then
    begin
      vout.Free;
      MakeError('', ecThenExpected, '');
      exit;
    end;
    vin := AllocStackReg(at2ut(FDefaultBoolType));
    if not WriteCalculation(vout, vin) then
    begin
      vin.Free;
      vout.Free;
      exit;
    end;
    BlockWriteByte(BlockInfo, cm_sf);
    if not WriteOutRec(vin, False) then
    begin
      MakeError('', ecInternalError, '00018');
      vin.Free;
      vout.Free;
      exit;
    end;
    BlockWriteByte(BlockInfo, 1);
    // vin must be freed before vout to maintain LIFO order for CM_PO generation
    vin.Free;
    vout.Free;
    BlockWriteByte(BlockInfo, cm_fg);
    BlockWriteLong(BlockInfo, $12345678);
    SPos := Length(BlockInfo.Proc.Data);
    FParser.Next; // skip then
    Block := TPSBlockInfo.Create(BlockInfo);
    Block.SubType := tifOneliner;
    if not ProcessSub(Block) then
    begin
      Block.Free;
      exit;
    end;
    Block.Free;
    if FParser.CurrTokenId = CSTII_Else then
    begin
      BlockWriteByte(BlockInfo, Cm_G);
      BlockWriteLong(BlockInfo, $12345678);
      EPos := Length(BlockInfo.Proc.Data);
      {$ifdef FPC_REQUIRES_PROPER_ALIGNMENT}unaligned{$else}Longint{$endif}(Longint((@BlockInfo.Proc.Data[SPos - 3])^)) := Length(BlockInfo.Proc.Data) - Longint(SPos);
      FParser.Next;
      Block := TPSBlockInfo.Create(BlockInfo);
      Block.SubType := tOneLiner;
      if not ProcessSub(Block) then
      begin
        Block.Free;
        exit;
      end;
      Block.Free;
      {$ifdef FPC_REQUIRES_PROPER_ALIGNMENT}unaligned{$else}Longint{$endif}(Longint((@BlockInfo.Proc.Data[EPos - 3])^)) := Length(BlockInfo.Proc.Data) - Longint(EPos);
    end
    else
      {$ifdef FPC_REQUIRES_PROPER_ALIGNMENT}unaligned{$else}Longint{$endif}(Longint((@BlockInfo.Proc.Data[SPos - 3])^)) := Length(BlockInfo.Proc.Data) - Longint(SPos) + 5 - 5;
    Result := True;
  end; {ProcessIf}

  function _ProcessLabel: Longint; {0 = failed; 1 = successful; 2 = no label}
  var
    I, H, J, K: Longint;
    lPops: Longint;
    s: tbtString;
  begin
    h := MakeHash(FParser.GetToken);
    for i := 0 to BlockInfo.Proc.FLabels.Count -1 do
    begin
      s := BlockInfo.Proc.FLabels[I];
      delete(s, 1, 4);
      if Longint((@s[1])^) = h then
      begin
        delete(s, 1, 4);
        if s = FParser.GetToken then
        begin
          s := BlockInfo.Proc.FLabels[I];
          Cardinal((@s[1])^) := Length(BlockInfo.Proc.Data);
          BlockInfo.Proc.FLabels[i] := s;
          if Length(BlockInfo.Proc.FLabelDepths) < Longint(BlockInfo.Proc.FLabels.Count) then
            SetLength(BlockInfo.Proc.FLabelDepths, BlockInfo.Proc.FLabels.Count);
          BlockInfo.Proc.FLabelDepths[I] := BlockInfo.Proc.ProcVars.Count;
          { the gotos before it: of their nops, those for what the jump leaves become pops }
          for J := 0 to Longint(BlockInfo.Proc.FGotos.Count) - 1 do
          begin
            s := BlockInfo.Proc.FGotos[J];
            if Longint((@s[5])^) <> I then
              Continue;
            lPops := Longint((@s[9])^) - BlockInfo.Proc.ProcVars.Count;
            if (lPops < 0) or (lPops > Longint((@s[13])^)) then
            begin
              MakeError('', ecInvalidJump, '');
              Result := 0;
              Exit;
            end;
            for K := 0 to lPops - 1 do
              BlockInfo.Proc.FData[Longint((@s[1])^) - 4 - Longint((@s[13])^) + K] := TbtAnsiChar(cm_po);
          end;
          FParser.Next;
          if fParser.CurrTokenId = CSTI_Colon then
          begin
            Result := 1;
            FParser.Next;
            exit;
          end else begin
            MakeError('', ecColonExpected, '');
            Result := 0;
            Exit;
          end;
        end;
      end;
    end;
    result := 2;
  end;

  function ProcessIdentifier: Boolean;
  var
    vin, vout: TPSValue;
  begin
    Result := False;
    Debug_WriteLine(BlockInfo);
    vin := Calc(CSTI_Assignment);//GetIdentifier(2);
    if vin <> nil then
    begin
      if vin is TPSValueVar then
      begin // assignment needed
        if FParser.CurrTokenId <> CSTI_Assignment then
        begin
          MakeError('', ecAssignmentExpected, '');
          vin.Free;
          exit;
        end;
        FParser.Next;
        vout := calc(CSTI_Semicolon);
        if vout = nil then
        begin
          vin.Free;
          exit;
        end;
        if not WriteCalculation(vout, vin) then
        begin
          vin.Free;
          vout.Free;
          exit;
        end;
        vin.Free;
        vout.Free;
      end else if vin is TPSValueProc then
      begin
        Result := _ProcessFunction(TPSValueProc(vin), nil);
        vin.Free;
        Exit;
      end else
      begin
        MakeError('', ecVariableExpected, '');
        vin.Free;
        REsult := False;
        exit;
      end;
    end
    else
    begin
      Result := False;
      exit;
    end;
    Result := True;
  end; {ProcessIdentifier}

  function ProcessRaise: Boolean;
  var
    L: Cardinal;
    Decl: TPSParametersDecl;
    Call: TPSValueProcNo;
    Msg: TPSValue;
    ExData: TPSValueData;
    Con: TPSConstant;
  begin
    Result := False;
    Debug_WriteLine(BlockInfo);
    FParser.Next; // skip RAISE
    if (FParser.CurrTokenId = CSTI_Semicolon) or (FParser.CurrTokenId = CSTII_End) or
       (FParser.CurrTokenId = CSTII_Else) or (FParser.CurrTokenId = CSTII_Except) or
       (FParser.CurrTokenId = CSTII_Finally) or (FParser.CurrTokenId = CSTII_until) then
    begin // bare 'raise': re-raise the current exception
      L := FindSystemProc('RaiseLastException');
      if L = InvalidVal then
      begin
        MakeError('', ecUnknownIdentifier, 'RaiseLastException');
        exit;
      end;
      Call := TPSValueProcNo.Create;
      Call.SetParserPos(FParser);
      Call.ProcNo := L;
      Call.ResultType := nil;
      Call.Parameters := TPSParameters.Create;
      Result := _ProcessFunction(Call, nil);
      Call.Free;
      exit;
    end;
    // 'raise <class>.Create(<message>)' compiles to
    // RaiseException(erCustomError, <message>); the class name is not
    // evaluated (scripts have no exception objects)
    if FParser.CurrTokenId <> CSTI_Identifier then
    begin
      MakeError('', ecIdentifierExpected, '');
      exit;
    end;
    FParser.Next;
    if FParser.CurrTokenId <> CSTI_Period then
    begin
      MakeError('', ecPeriodExpected, '');
      exit;
    end;
    FParser.Next;
    if (FParser.CurrTokenId <> CSTI_Identifier) or (FParser.GetToken <> 'CREATE') then
    begin
      MakeError('', ecIdentifierExpected, FParser.OriginalToken);
      exit;
    end;
    FParser.Next;
    if FParser.CurrTokenId <> CSTI_OpenRound then
    begin
      MakeError('', ecOpenRoundExpected, '');
      exit;
    end;
    FParser.Next;
    L := FindSystemProc('RaiseException');
    Con := GetConstant('erCustomError');
    if (L = InvalidVal) or (Con = nil) then
    begin
      MakeError('', ecUnknownIdentifier, 'RaiseException');
      exit;
    end;
    Msg := Calc(CSTI_CloseRound);
    if Msg = nil then
      exit;
    if FParser.CurrTokenId <> CSTI_CloseRound then
    begin
      MakeError('', ecCloseRoundExpected, '');
      Msg.Free;
      exit;
    end;
    FParser.Next;
    if TPSProcedure(FProcs[L]).ClassType = TPSInternalProcedure then
      Decl := TPSInternalProcedure(FProcs[L]).Decl
    else
      Decl := TPSExternalProcedure(FProcs[L]).RegProc.Decl;
    ExData := TPSValueData.Create;
    ExData.SetParserPos(FParser);
    ExData.Data := NewVariant(at2ut(Con.Value.FType));
    ExData.Data.tu32 := Con.Value.tu32;
    Call := TPSValueProcNo.Create;
    Call.SetParserPos(FParser);
    Call.ProcNo := L;
    Call.ResultType := Decl.Result;
    Call.Parameters := TPSParameters.Create;
    Call.Parameters.Add.Val := ExData;
    Call.Parameters.Add.Val := Msg;
    if not ValidateParameters(BlockInfo, Call.Parameters, Decl) then
    begin
      Call.Free;
      exit;
    end;
    Result := _ProcessFunction(Call, nil);
    Call.Free;
  end; {ProcessRaise}

  function ProcessCase: Boolean;
  var
    V1, V2, TempRec, Val, CalcItem: TPSValue;
    lSelector: TPSValue;
    p: TPSBinValueOp;
    SPos, CurrP: Cardinal;
    I: Longint;
    EndReloc: TPSList;
    Block: TPSBlockInfo;

    function NewRec(val: TPSValue): TPSValueReplace;
    begin
      Result := TPSValueReplace.Create;
      Result.SetParserPos(FParser);
      Result.FNewValue := Val;
      Result.FreeNewValue := False;
    end;

    function Combine(v1, v2: TPSValue; Op: TPSBinOperatorType): TPSValue;
    begin
      if V1 = nil then
      begin
        Result := v2;
      end else if v2 = nil then
      begin
        Result := V1;
      end else
      begin
        Result := TPSBinValueOp.Create;
        TPSBinValueOp(Result).FType := FDefaultBoolType;
        TPSBinValueOp(Result).Operator := Op;
        Result.SetParserPos(FParser);
        TPSBinValueOp(Result).FVal1 := V1;
        TPSBinValueOp(Result).FVal2 := V2;
      end;
    end;


  begin
    Debug_WriteLine(BlockInfo);
    FParser.Next;
    lSelector := nil;
    Val := calc(CSTII_of);
    Result := Assigned(Val);
    if not Result then
      Exit;
    Result := FParser.CurrTokenId = CSTII_Of;
    if not Result then
    begin
      MakeError('', ecOfExpected, '');
      val.Free;
      exit;
    end; {if}
    if GetTypeNo(BlockInfo, Val) = nil then
    begin
      MakeError('', ecTypeMismatch, '');
      val.Free;
      Result := False;
      exit;
    end; {if}
    FParser.Next;
    TempRec := AllocStackReg(GetTypeNo(BlockInfo, Val));
    Result := WriteCalculation(Val, TempRec);
    if not Result then
    begin
      TempRec.Free;
      lSelector.Free;
      val.Free;
      exit;
    end; {if}
    { the selector's own values (a field of a function's record result) lie under TempRec, so the selector
      is freed after it: freed here, it popped TempRec }
    lSelector := Val;
    EndReloc := TPSList.Create;
    CalcItem := AllocStackReg(at2ut(FDefaultBoolType));
    SPos := Length(BlockInfo.Proc.Data);
    repeat
      V1 := nil;
      while true do
      begin
        Val := calc(CSTI_Colon);
        if (Val <> nil) and (GetTypeNo(BlockInfo, Val) = nil) and (Val.ClassType <> TPSValueNil) then
        begin
          MakeError('', ecTypeMismatch, '');
          Val.Free;
          Val := nil;
        end;
        Result := (Val <> nil);
        if not Result then
        begin
          V1.Free;
          CalcItem.Free;
          TempRec.Free;
          lSelector.Free;
          EndReloc.Free;
          exit;
        end;
        if fParser.CurrTokenID = CSTI_TwoDots then begin
          FParser.Next;
          V2 := Calc(CSTI_colon);
          if (V2 <> nil) and (GetTypeNo(BlockInfo, V2) = nil) and (V2.ClassType <> TPSValueNil) then
          begin
            MakeError('', ecTypeMismatch, '');
            V2.Free;
            V2 := nil;
          end;
          Result := (V2 <> nil);
          if not Result then begin
            V1.Free;
            CalcItem.Free;
            TempRec.Free;
            lSelector.Free;
            EndReloc.Free;
            Val.Free;
            exit;
          end;
          p := TPSBinValueOp.Create;
          p.SetParserPos(FParser);
          p.Operator := otGreaterEqual;
          p.aType := at2ut(FDefaultBoolType);
          p.Val2 := Val;
          p.Val1 := NewRec(TempRec);
          Val := p;
          p := TPSBinValueOp.Create;
          p.SetParserPos(FParser);
          p.Operator := otLessEqual;
          p.aType := at2ut(FDefaultBoolType);
          p.Val2 := V2;
          p.Val1 := NewRec(TempRec);
          P := TPSBinValueOp(Combine(Val,P, otAnd));
        end else begin
          p := TPSBinValueOp.Create;
          p.SetParserPos(FParser);
          p.Operator := otEqual;
          p.aType := at2ut(FDefaultBoolType);
          p.Val1 := Val;
          p.Val2 := NewRec(TempRec);
        end;
        V1 := Combine(V1, P, otOr);
        if FParser.CurrTokenId = CSTI_Colon then Break;
        Result := FParser.CurrTokenID = CSTI_Comma;
        if not Result then
        begin
          MakeError('', ecColonExpected, '');
          V1.Free;
          CalcItem.Free;
          TempRec.Free;
          lSelector.Free;
          EndReloc.Free;
          exit;
        end;
        FParser.Next;
      end;
      FParser.Next;
      Result := WriteCalculation(V1, CalcItem);
      if not Result then
      begin
        CalcItem.Free;
        v1.Free;
        TempRec.Free;
        lSelector.Free;
        EndReloc.Free;
        exit;
      end;
      v1.Free;
      BlockWriteByte(BlockInfo, Cm_CNG);
      BlockWriteLong(BlockInfo, $12345678);
      CurrP := Length(BlockInfo.Proc.Data);
      WriteOutRec(CalcItem, False);
      Block := TPSBlockInfo.Create(BlockInfo);
      Block.SubType := tifOneliner;
      Result := ProcessSub(Block);
      if not Result then
      begin
        Block.Free;
        CalcItem.Free;
        TempRec.Free;
        lSelector.Free;
        EndReloc.Free;
        exit;
      end;
      Block.Free;
      BlockWriteByte(BlockInfo, Cm_G);
      BlockWriteLong(BlockInfo, $12345678);
      EndReloc.Add(Pointer(Length(BlockInfo.Proc.Data)));
      {$ifdef FPC_REQUIRES_PROPER_ALIGNMENT}unaligned{$else}Cardinal{$endif}(Cardinal((@BlockInfo.Proc.Data[CurrP - 3])^)) := Cardinal(Length(BlockInfo.Proc.Data)) - CurrP - 5;
      if FParser.CurrTokenID = CSTI_Semicolon then FParser.Next;
      if FParser.CurrTokenID = CSTII_Else then
      begin
        FParser.Next;
        Block := TPSBlockInfo.Create(BlockInfo);
        Block.SubType := tCaseElse;
        Result := ProcessSub(Block);
        if not Result then
        begin
          Block.Free;
          CalcItem.Free;
          TempRec.Free;
          lSelector.Free;
          EndReloc.Free;
          exit;
        end;
        Block.Free;
        if FParser.CurrTokenID = CSTI_Semicolon then FParser.Next;
        Result := FParser.CurrtokenId = CSTII_End;
        if not Result then
        begin
          MakeError('', ecEndExpected, '');
          CalcItem.Free;
          TempRec.Free;
          lSelector.Free;
          EndReloc.Free;
          exit;
        end;
      end;
    until FParser.CurrTokenID = CSTII_End;
    FParser.Next;
    for i := 0 to EndReloc.Count -1 do
      {$ifdef FPC_REQUIRES_PROPER_ALIGNMENT}unaligned{$else}Cardinal{$endif}(Cardinal((@BlockInfo.Proc.Data[Cardinal(EndReloc[I])- 3])^)) := Cardinal(Length(BlockInfo.Proc.Data)) - Cardinal(EndReloc[I]);
    CalcItem.Free;
    TempRec.Free;
    lSelector.Free;
    EndReloc.Free;
    { a Break or Continue in an arm pops the selector and condition itself, with every other value pushed
      since its loop's body began }
    if HasInvalidJumps(SPos, Length(BlockInfo.Proc.Data), True) then
    begin
      Result := False;
      exit;
    end;
    Result := True;
  end; {ProcessCase}
  function ProcessGoto: Boolean;
  var
    I, H, J: Longint;
    lDepth, lPops, lReserve: Longint;
    s: tbtString;
  begin
    Debug_WriteLine(BlockInfo);
    FParser.Next;
    h := MakeHash(FParser.GetToken);
    for i := 0 to BlockInfo.Proc.FLabels.Count -1 do
    begin
      s := BlockInfo.Proc.FLabels[I];
      delete(s, 1, 4);
      if Longint((@s[1])^) = h then
      begin
        delete(s, 1, 4);
        if s = FParser.GetToken then
        begin
          FParser.Next;
          { a label already set is no deeper than the goto: the jump pops the
            difference; before a label not yet set go as many nops as there are
            temporaries on the stack, and setting the label turns those its
            jump leaves into pops.  Each goto: its end, the label, its depth
            and its nops. }
          lDepth := BlockInfo.Proc.ProcVars.Count;
          lPops := 0;
          lReserve := 0;
          s := BlockInfo.Proc.FLabels[I];
          if Longint((@s[1])^) <> -1 then
          begin
            lPops := lDepth - BlockInfo.Proc.FLabelDepths[I];
            if lPops < 0 then
            begin
              MakeError('', ecInvalidJump, '');
              Result := False;
              Exit;
            end;
          end else
            for J := 0 to lDepth - 1 do
              if TPSProcVar(BlockInfo.Proc.ProcVars[J]).Name = '' then
                Inc(lReserve);
          for J := 1 to lPops do
            BlockWriteByte(BlockInfo, cm_po);
          for J := 1 to lReserve do
            BlockWriteByte(BlockInfo, cm_nop);
          BlockWriteByte(BlockInfo, Cm_G);
          BlockWriteLong(BlockInfo, $12345678);
          BlockInfo.Proc.FGotos.Add(PS_mi2s(length(BlockInfo.Proc.Data))+PS_mi2s(i)+PS_mi2s(lDepth)+PS_mi2s(lReserve));
          Result := True;
          exit;
        end;
      end;
    end;
    MakeError('', ecUnknownIdentifier, FParser.OriginalToken);
    Result := False;
  end; {ProcessGoto}

  function ProcessWith: Boolean;
  var
    Block: TPSBlockInfo;
    aVar, aReplace: TPSValue;
    aType: TPSType;

    iStartOffset: Integer;

    tmp: TPSValue;
    lPrepared: array of TPSValue;

    { releases every subject's preparation, last first. Each is kept until the statement's end -- a function
      result's preparation holds the result the body reads -- and released there or on a failing exit }
    procedure ReleasePrepared;
    var
      lIdx: Longint;
      lPrep: TPSValue;
    begin
      for lIdx := High(lPrepared) downto 0 do
      begin
        lPrep := lPrepared[lIdx];
        AfterWriteOutRec(lPrep);
      end;
    end;

  begin
    Result := False;
    Debug_WriteLine(BlockInfo);
    Block := TPSBlockInfo.Create(BlockInfo);
    Block.SubType := tOneLiner;

    FParser.Next;
    tmp := nil;
    repeat
      aVar := GetIdentifier(0);
      if aVar = nil then
      begin
        ReleasePrepared;
        block.Free;
        exit;
      end;
      { a class type, with TFoo do: its class members, as Delphi opens them, through no value and no code
        (WithClassMember) }
      if (aVar is TPSValueData) and (TPSValueData(aVar).Data.FType.BaseType = btType) and
        (TPSValueData(aVar).Data.ttype is TPSClassType) then
      begin
        aReplace := TPSValueReplace.Create;
        aReplace.SetParserPos(FParser);
        TPSValueReplace(aReplace).FreeOldValue := True;
        TPSValueReplace(aReplace).OldValue := aVar;
      end else
      begin
        AType := GetTypeNo(BlockInfo, aVar);
        if (AType = nil) or ((aType.BaseType <> btRecord) and (aType.BaseType <> btClass)) then
        begin
          MakeError('', ecClassTypeExpected, '');
          ReleasePrepared;
          aVar.Free;
          Block.Free;
          exit;
        end;

        aReplace := TPSValueReplace.Create;
        aReplace.SetParserPos(FParser);
        TPSValueReplace(aReplace).FreeOldValue := True;
        TPSValueReplace(aReplace).FreeNewValue := True;
        TPSValueReplace(aReplace).OldValue := aVar;

        //if aVar.InheritsFrom(TPSVar) then TPSVar(aVar).Use;
        tmp := AllocPointer(GetTypeNo(BlockInfo, aVar));
        TPSProcVar(BlockInfo.Proc.ProcVars[TPSValueAllocatedStackVar(tmp).LocalVarNo]).Use;
        { a subject that fails to compile stops the statement: its error was recorded, the compile went on and
          emitted an instruction without its operand }
        if not (PreWriteOutRec(tmp, GetTypeNo(BlockInfo, tmp)) and PreWriteOutRec(aVar, GetTypeNo(BlockInfo, aVar))) then
        begin
          ReleasePrepared;
          tmp.Free;
          aReplace.Free;
          Block.Free;
          Result := False;
          exit;
        end;
        SetLength(lPrepared, Length(lPrepared) + 1);
        lPrepared[High(lPrepared)] := aVar;
        BlockWriteByte(BlockInfo, cm_sp);
        if not (WriteOutRec(tmp, false) and WriteOutRec(aVar, false)) then
        begin
          { a constant -- a host's of a record or class type -- has no address }
          MakeError('', ecVariableExpected, '');
          ReleasePrepared;
          tmp.Free;
          aReplace.Free;
          Block.Free;
          Result := False;
          exit;
        end;
        TPSValueReplace(aReplace).NewValue := tmp;
      end;
      Block.WithList.Add(aReplace);

      if FParser.CurrTokenID = CSTII_do then
      begin
        FParser.Next;
        Break;
      end else
      if FParser.CurrTokenId <> CSTI_Comma then
      begin
        MakeError('', ecDoExpected, '');
        ReleasePrepared;
        Block.Free;
        exit;
      end;
      FParser.Next;
    until False;


    iStartOffset := Length(Block.Proc.Data);

    if not (ProcessSub(Block) and (not HasInvalidJumps(iStartOffset,Length(BlockInfo.Proc.Data) + 1, True)) )  then
    begin
      ReleasePrepared;
      Block.Free;
      exit;
    end;

    ReleasePrepared;
    if tmp <> nil then
      AfterWriteOutRec(tmp);
    Block.Free;
    Result := True;
  end;

  function ProcessTry: Boolean;
  var
    FStartOffset: Cardinal;
    iBlockStartOffset: Integer;
    Block: TPSBlockInfo;
    lOldLoopTryDepth: Longint;
  begin
    Result := False;
    FParser.Next;
    BlockWriteByte(BlockInfo, cm_puexh);
    FStartOffset := Length(BlockInfo.Proc.Data) + 1;
    BlockWriteLong(BlockInfo, InvalidVal);
    BlockWriteLong(BlockInfo, InvalidVal);
    BlockWriteLong(BlockInfo, InvalidVal);
    BlockWriteLong(BlockInfo, InvalidVal);
    Block := TPSBlockInfo.Create(BlockInfo);
    Block.SubType := tTry;
    lOldLoopTryDepth := FLoopTryDepth;
    if (FTryCount = 0) and (FExceptFinallyCount = 0) then
      FLoopTryDepth := BlockInfo.Proc.ProcVars.Count;
    inc(FTryCount);
    if ProcessSub(Block) and (not HasInvalidJumps(FStartOffset,Length(BlockInfo.Proc.Data) + 1, False))  then
    begin
      dec(FTryCount);
      Block.Free;
      BlockWriteByte(BlockInfo, cm_poexh);
      BlockWriteByte(BlockInfo, 0);
      if FParser.CurrTokenID = CSTII_Except then
      begin
        FParser.Next;
        Cardinal((@BlockInfo.Proc.Data[FStartOffset + 4])^) := Cardinal(Length(BlockInfo.Proc.Data)) - FStartOffset - 15;
        iBlockStartOffset := Length(BlockInfo.Proc.Data) ;
        Block := TPSBlockInfo.Create(BlockInfo);
        Block.SubType := tTryEnd;
        inc(FExceptFinallyCount);
        if ProcessSub(Block) and (not HasInvalidJumps(iBlockStartOffset,Length(BlockInfo.Proc.Data) + 1, False))  then
        begin
          dec(FExceptFinallyCount);
          Block.Free;
          BlockWriteByte(BlockInfo, cm_poexh);
          BlockWriteByte(BlockInfo, 2);
          if FParser.CurrTokenId = CSTII_Finally then
          begin
            Cardinal((@BlockInfo.Proc.Data[FStartOffset + 8])^) := Cardinal(Length(BlockInfo.Proc.Data)) - FStartOffset - 15;
            iBlockStartOffset := Length(BlockInfo.Proc.Data) ;
            Block := TPSBlockInfo.Create(BlockInfo);
            Block.SubType := tTryEnd;
            FParser.Next;
           inc(FExceptFinallyCount);
            if ProcessSub(Block)  and (not HasInvalidJumps(iBlockStartOffset,Length(BlockInfo.Proc.Data) + 1, False))  then
            begin
              dec(FExceptFinallyCount);
              Block.Free;
              if FParser.CurrTokenId = CSTII_End then
              begin
                BlockWriteByte(BlockInfo, cm_poexh);
                BlockWriteByte(BlockInfo, 3);
              end else begin
                MakeError('', ecEndExpected, '');
                exit;
              end;
            end else
            begin
              Block.Free;
              dec(FExceptFinallyCount);
              exit;
            end;
          end else if FParser.CurrTokenID <> CSTII_End then
          begin
            MakeError('', ecEndExpected, '');
            exit;
          end;
          FParser.Next;
        end else
        begin
          Block.Free;
          dec(FExceptFinallyCount);
          exit;
        end;
      end else if FParser.CurrTokenId = CSTII_Finally then
      begin
        FParser.Next;
        Cardinal((@BlockInfo.Proc.Data[FStartOffset])^) := Cardinal(Length(BlockInfo.Proc.Data)) - FStartOffset - 15;
        iBlockStartOffset := Length(BlockInfo.Proc.Data) ;
        Block := TPSBlockInfo.Create(BlockInfo);
        Block.SubType := tTryEnd;
        inc(FExceptFinallyCount);
        if ProcessSub(Block)  and (not HasInvalidJumps(iBlockStartOffset,Length(BlockInfo.Proc.Data) + 1, False)) then
        begin
          dec(FExceptFinallyCount);
          Block.Free;
          BlockWriteByte(BlockInfo, cm_poexh);
          BlockWriteByte(BlockInfo, 1);
          if FParser.CurrTokenId = CSTII_Except then
          begin
            Cardinal((@BlockInfo.Proc.Data[FStartOffset + 4])^) := Cardinal(Length(BlockInfo.Proc.Data)) - FStartOffset - 15;
            iBlockStartOffset := Length(BlockInfo.Proc.Data) ;
            FParser.Next;
            Block := TPSBlockInfo.Create(BlockInfo);
            Block.SubType := tTryEnd;
            inc(FExceptFinallyCount);
            if ProcessSub(Block) and (not HasInvalidJumps(iBlockStartOffset,Length(BlockInfo.Proc.Data) + 1, False)) then
            begin
              dec(FExceptFinallyCount);
              Block.Free;
              if FParser.CurrTokenId = CSTII_End then
              begin
                BlockWriteByte(BlockInfo, cm_poexh);
                BlockWriteByte(BlockInfo, 2);
              end else begin
                MakeError('', ecEndExpected, '');
                exit;
              end;
            end else
            begin
              Block.Free;
              dec(FExceptFinallyCount);
              exit;
            end;
          end else if FParser.CurrTokenID <> CSTII_End then
          begin
            MakeError('', ecEndExpected, '');
            exit;
          end;
          FParser.Next;
        end else
        begin
          Block.Free;
          dec(FExceptFinallyCount);
          exit;
        end;
      end;
    end else
    begin
      Block.Free;
      dec(FTryCount);
      exit;
    end;
    Cardinal((@BlockInfo.Proc.Data[FStartOffset + 12])^) := Cardinal(Length(BlockInfo.Proc.Data)) - FStartOffset - 15;
    FLoopTryDepth := lOldLoopTryDepth;
    Result := True;
  end; {ProcessTry}

var
  i: Integer;
  Block: TPSBlockInfo;

begin
  Result := False;
  if (BlockInfo.SubType = tProcBegin) or (BlockInfo.SubType= tMainBegin) or
{$IFDEF PS_USESSUPPORT}
     (BlockInfo.SubType = tUnitInit) or (BlockInfo.SubType= tUnitFinish) or // NvdS
{$endif}
     (BlockInfo.SubType= tSubBegin) then
  begin
    FParser.Next; // skip CSTII_Begin
  end;
  while True do
  begin
    case FParser.CurrTokenId of
      CSTII_Goto:
        begin
          if not ProcessGoto then
            Exit;
          if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
            break;
        end;
      CSTII_With:
        begin
          if not ProcessWith then
            Exit;
          if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
            break;
        end;
      CSTII_Try:
        begin
          if not ProcessTry then
            Exit;
          if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
            break;
        end;
      CSTII_Finally, CSTII_Except:
        begin
          if (BlockInfo.SubType = tTry) or (BlockInfo.SubType = tTryEnd) then
            Break
          else
            begin
              MakeError('', ecEndExpected, '');
              Exit;
            end;
        end;
      CSTII_Begin:
        begin
          Block := TPSBlockInfo.Create(BlockInfo);
          Block.SubType := tSubBegin;
          if not ProcessSub(Block) then
          begin
            Block.Free;
            Exit;
          end;
          Block.Free;

          FParser.Next; // skip END
          if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
            break;
        end;
      CSTI_Semicolon:
        begin

          if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
            break
          else FParser.Next;
        end;
      CSTII_until:
        begin
          Debug_WriteLine(BlockInfo);
          if BlockInfo.SubType = tRepeat then
          begin
            break;
          end
          else
          begin
            MakeError('', ecIdentifierExpected, '');
            exit;
          end;
          if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
            break;
        end;
      CSTII_Else:
        begin
          if BlockInfo.SubType = tifOneliner then
            break
          else
          begin
            MakeError('', ecIdentifierExpected, '');
            exit;
          end;
        end;
      CSTII_repeat:
        begin
          if not ProcessRepeat then
            exit;
          if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
            break;
        end;
      CSTII_For:
        begin
          if not ProcessFor then
            exit;
          if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
            break;
        end;
      CSTII_While:
        begin
          if not ProcessWhile then
            exit;
          if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
            break;
        end;
      CSTII_Exit:
        begin
          Debug_WriteLine2(BlockInfo, BlockInfo.SubType = tProcBegin);
          BlockWriteByte(BlockInfo, Cm_R);
          FParser.Next;
          { Exit takes no value: `Exit(F())` compiled as Exit and a call after it that never ran }
          if FParser.CurrTokenId = CSTI_OpenRound then
          begin
            MakeError('', ecSemicolonExpected, '');
            exit;
          end;
          if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
            break;
        end;
      CSTII_Case:
        begin
          if not ProcessCase then
            exit;
          if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
            break;
        end;
      CSTII_If:
        begin
          if not ProcessIf then
            exit;
          if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
            break;
        end;
      CSTI_OpenRound,
      CSTI_Identifier:
        begin
          case _ProcessLabel of
            0: Exit;
            1: ;
            else
            begin
              if (FParser.GetToken = 'BREAK') and not NameIsDeclared(BlockInfo.Proc, 'BREAK') then
              begin
                if FBreakOffsets = nil then
                begin
                  MakeError('', ecNotInLoop, '');
                  exit;
                end;
                { leave every exception frame the jump crosses, innermost first: each runs its pending finally
                  and comes back here, as Exit does -- 0 and 1 went on at the end of the try statement }
                for i := 0 to FExceptFinallyCount + FTryCount - 1 do
                begin
                  BlockWriteByte(BlockInfo, cm_poexh);
                  BlockWriteByte(BlockInfo, 4);
                end;

                { every value pushed since the loop's body began -- a with's pointers and temporaries, a case's
                  selector and condition -- which the jump out of them passes over; the frames left above
                  removed those inside their try statements }
                if FExceptFinallyCount + FTryCount > 0 then
                  for i := FLoopStackDepth to FLoopTryDepth - 1 do
                    BlockWriteByte(BlockInfo, cm_po)
                else
                  for i := FLoopStackDepth to Longint(BlockInfo.Proc.ProcVars.Count) - 1 do
                    BlockWriteByte(BlockInfo, cm_po);
                BlockWriteByte(BlockInfo, Cm_G);
                BlockWriteLong(BlockInfo, $12345678);
                FBreakOffsets.Add(Pointer(Length(BlockInfo.Proc.Data)));
                FParser.Next;
                if (BlockInfo.SubType= tifOneliner) or (BlockInfo.SubType = TOneLiner) then
                  break;
              end else if (FParser.GetToken = 'CONTINUE') and not NameIsDeclared(BlockInfo.Proc, 'CONTINUE') then
              begin
                if FBreakOffsets = nil then
                begin
                  MakeError('', ecNotInLoop, '');
                  exit;
                end;
                { leave every exception frame the jump crosses, innermost first: each runs its pending finally
                  and comes back here, as Exit does -- 0 and 1 went on at the end of the try statement }
                for i := 0 to FExceptFinallyCount + FTryCount - 1 do
                begin
                  BlockWriteByte(BlockInfo, cm_poexh);
                  BlockWriteByte(BlockInfo, 4);
                end;

                { every value pushed since the loop's body began -- a with's pointers and temporaries, a case's
                  selector and condition -- which the jump out of them passes over; the frames left above
                  removed those inside their try statements }
                if FExceptFinallyCount + FTryCount > 0 then
                  for i := FLoopStackDepth to FLoopTryDepth - 1 do
                    BlockWriteByte(BlockInfo, cm_po)
                else
                  for i := FLoopStackDepth to Longint(BlockInfo.Proc.ProcVars.Count) - 1 do
                    BlockWriteByte(BlockInfo, cm_po);
                BlockWriteByte(BlockInfo, Cm_G);
                BlockWriteLong(BlockInfo, $12345678);
                FContinueOffsets.Add(Pointer(Length(BlockInfo.Proc.Data)));
                FParser.Next;
                if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
                  break;
              end else if FParser.GetToken = 'RAISE' then
              begin
                if not ProcessRaise then
                  exit;
                if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
                  break;
              end else
              if not ProcessIdentifier then
                exit;
              if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
                break;
            end;
          end; {case}
          
          if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
            break;

        end;
    {$IFDEF PS_USESSUPPORT}
      CSTII_Finalization:                            //NvdS
        begin                                        //
          if (BlockInfo.SubType = tUnitInit) then    //
          begin                                      //
            break;                                   //
          end                                        //
          else                                       //
          begin                                      //
            MakeError('', ecIdentifierExpected, ''); //
            exit;                                    //
          end;                                       //
        end;                                         //nvds
    {$endif}
      CSTII_End:
        begin
          if (BlockInfo.SubType = tTryEnd) or (BlockInfo.SubType = tMainBegin) or
             (BlockInfo.SubType = tSubBegin) or (BlockInfo.SubType = tifOneliner) or
             (BlockInfo.SubType = tProcBegin) or (BlockInfo.SubType = TOneLiner) or
             (BlockInfo.SubType = tCaseElse)
    {$IFDEF PS_USESSUPPORT} or (BlockInfo.SubType = tUnitInit) or (BlockInfo.SubType = tUnitFinish) {$endif} then //nvds
          begin
            break;
          end
          else
          begin
            MakeError('', ecIdentifierExpected, '');
            exit;
          end;
        end;
      CSTI_EOF:
        begin
          MakeError('', ecUnexpectedEndOfFile, '');
          exit;
        end;
    else
      begin
        MakeError('', ecIdentifierExpected, '');
        exit;
      end;
    end;
  end;
  if (BlockInfo.SubType = tMainBegin) or (BlockInfo.SubType = tProcBegin)
 {$IFDEF PS_USESSUPPORT} or (BlockInfo.SubType = tUnitInit) or (BlockInfo.SubType = tUnitFinish) {$endif} then  //nvds
  begin
    Debug_WriteLine2(BlockInfo, BlockInfo.SubType = tProcBegin);
    BlockWriteByte(BlockInfo, Cm_R);
    {$IFDEF PS_USESSUPPORT}
    if FParser.CurrTokenId = CSTII_End then //nvds
    begin
    {$endif}
      FParser.Next; // skip end
      if ((BlockInfo.SubType = tMainBegin)
    {$IFDEF PS_USESSUPPORT} or (BlockInfo.SubType = tUnitInit) or (BlockInfo.SubType = tUnitFinish){$endif}) //nvds
         and (FParser.CurrTokenId <> CSTI_Period) then
      begin
        MakeError('', ecPeriodExpected, '');
        exit;
      end;
      if (BlockInfo.SubType = tProcBegin) and (FParser.CurrTokenId <> CSTI_Semicolon) then
      begin
        MakeError('', ecSemicolonExpected, '');
        exit;
      end;
      FParser.Next;
    {$IFDEF PS_USESSUPPORT}
    end;   //nvds
    {$endif}
  end
  else if (BlockInfo.SubType = tifOneliner) or (BlockInfo.SubType = TOneLiner) then
  begin
    if (FParser.CurrTokenID <> CSTII_Else) and (FParser.CurrTokenID <> CSTII_End) then
      if FParser.CurrTokenID <> CSTI_Semicolon then
      begin
        MakeError('', ecSemicolonExpected, '');
        exit;
      end;
  end;

  Result := True;
end;
procedure TPSPascalCompiler.UseProc(procdecl: TPSParametersDecl);
var
  i: Longint;
begin
  if procdecl.Result <> nil then
    procdecl.Result := at2ut(procdecl.Result);
  for i := 0 to procdecl.ParamCount -1 do
    procdecl.Params[i].aType := at2ut(procdecl.Params[i].aType);
end;

function TPSPascalCompiler.at2ut(p: TPSType): TPSType;
var
  i: Longint;
begin
  p := GetTypeCopyLink(p);
  if p = nil then
  begin
    Result := nil;
    exit;
  end;
  if not p.Used then
  begin
    p.Use;
    case p.BaseType of
      btStaticArray, btArray: TPSArrayType(p).ArrayTypeNo := at2ut(TPSArrayType(p).ArrayTypeNo);
      btRecord:
        begin
          for i := 0 to TPSRecordType(p).RecValCount -1 do
            TPSRecordType(p).RecVal(i).aType := at2ut(TPSRecordType(p).RecVal(i).aType);
        end;
      btSet: TPSSetType(p).SetType := at2ut(TPSSetType(p).SetType);
      btProcPtr:
          UseProc(TPSProceduralType(p).ProcDef);
    end;
    p.FFinalTypeNo := FCurrUsedTypeNo;
    inc(FCurrUsedTypeNo);
  end;
  Result := p;
end;

function TPSPascalCompiler.ProcessLabelForwards(Proc: TPSInternalProcedure): Boolean;
var
  i: Longint;
  s, s2: tbtString;
begin
  for i := 0 to Proc.FLabels.Count -1 do
  begin
    s := Proc.FLabels[I];
    if Longint((@s[1])^) = -1 then
    begin
      delete(s, 1, 8);
      MakeError('', ecUnSetLabel, s);
      Result := False;
      exit;
    end;
  end;
  for i := Proc.FGotos.Count -1 downto 0 do
  begin
    s := Proc.FGotos[I];
    s2 := Proc.FLabels[Cardinal((@s[5])^)];
    Cardinal((@Proc.Data[Cardinal((@s[1])^)-3])^) :=  Cardinal((@s2[1])^) - Cardinal((@s[1])^) ;
  end;
  Result := True;
end;

type
  TCompilerState = (csStart, csProgram, csUnit, csUses, csInterface, csInterfaceUses, csImplementation);

function TPSPascalCompiler.Compile(const s: tbtString): Boolean;
var
  lOuter  : Boolean;
  {$IFDEF PS_USESSUPPORT}
  lModule : tbtString;
  {$ENDIF}
begin
  lOuter := fInCompile = 0;
  {$IFDEF PS_USESSUPPORT}
  lModule := fModule;
  {$ENDIF}
  try
    Result := CompileText(s);
  except
    { an exception ends the compilation the host started: what it made is
      released, so that the next one is not taken for a unit of it; a unit's
      own compilation leaves that to the uses clause that named it }
    if lOuter then
    begin
      {$IFDEF PS_USESSUPPORT}
      fModule := lModule;
      {$ENDIF}
      fInCompile := 0;
      if FGlobalBlock <> nil then
        ReleaseCompileState;
    end;
    raise;
  end;
end;

function TPSPascalCompiler.CompileText(const s: tbtString): Boolean;
var
  Position: TCompilerState;
  i: Longint;
  lRaised: Boolean;
  {$IFDEF PS_USESSUPPORT}
  OldFileName: tbtString;
  OldParser  : TPSPascalParser;
  OldIsUnit  : Boolean;
  OldUnit    : TPSUnit;
  {$ENDIF}

  procedure Cleanup;
  begin
    {$IFDEF PS_USESSUPPORT}
    if fInCompile>1 then
    begin
      dec(fInCompile);
      exit;
    end;
    {$ENDIF}
    ReleaseCompileState;
  end;

  function MakeOutput: Boolean;

    procedure WriteByte(b: Byte);
    begin
      {$IFDEF FPC}
      _PSAppendByteA(FOutput, b);
      {$ELSE}
      FOutput := FOutput + TbtAnsiChar(b);
      {$ENDIF}
    end;

    procedure WriteData(const Data; Len: Longint);
    var
      l: Longint;
    begin
      if Len < 0 then Len := 0;
      if Len > 0 then
      begin
        l := Length(FOutput);
        SetLength(FOutput, l + Len);
        Move(Data, FOutput[l + 1], Len);
      end;
    end;

    procedure WriteLong(l: Cardinal);
    begin
      WriteData(l, 4);
    end;

    function WriteAttributeValue(p: PIfRVariant): Boolean;
    var
      BaseType: TPSBaseType; { Just so we can't end up with an empty var block }
      {$IFNDEF PS_NOINT64}
      {$IFDEF CPU64_and_TExtended80Rec_present}
      TempReallyExtended: TExtended80Rec;
      {$ENDIF}
      {$IFDEF CPUX64}
      TempDouble: Double;
      {$ENDIF}
      {$ENDIF}
    begin
      Result := True;

      WriteLong(p^.FType.FinalTypeNo);
      BaseType := p.FType.BaseType;
      case BaseType of
      btType: WriteLong(p^.ttype.FinalTypeNo);
      {$IFNDEF PS_NOWIDESTRING}
      btWideString:
        begin
          WriteLong(Length(tbtWideString(p^.twidestring)));
          if Length(tbtWideString(p^.twidestring)) > 0 then
            WriteData(tbtwidestring(p^.twidestring)[1], 2*Length(tbtWideString(p^.twidestring)));
        end;
      btUnicodeString:
        begin
          WriteLong(Length(tbtUnicodestring(p^.tunistring)));
          if Length(tbtUnicodestring(p^.tunistring)) > 0 then
            WriteData(tbtUnicodestring(p^.tunistring)[1], 2*Length(tbtUnicodestring(p^.tunistring)));
        end;
      btWideChar: WriteData(p^.twidechar, 2);
      {$ENDIF}
      btSingle: WriteData(p^.tsingle, sizeof(tbtSingle));
      btDouble: WriteData(p^.tdouble, sizeof(tbtDouble));
      btExtended:
        begin
          {$IFNDEF PS_NOINT64}
          if FExecIs64Bit then begin
            {$IFDEF CPUX64}
            { as BlockWriteVariant: a Double on Windows, the 10 bytes where
              Extended has them }
            if SizeOf(tbtExtended) <> SizeOf(tbtDouble) then
              WriteData(p^.textended, sizeof(tbtExtended))
            else
            begin
              TempDouble := p^.textended;
              WriteData(TempDouble, sizeof(tbtDouble));
            end;
            {$ELSE}
            WriteData(p^.textended, sizeof(tbtExtended));
            {$ENDIF}
          end else begin
            {$IFDEF CPU64_and_TExtended80Rec_present}
            { On 32-bit Exec, Extended is not an alias for Double, so write a real Extended instead, using TExtended80Rec }
            TempReallyExtended := TExtended80Rec(p^.textended);
            WriteData(TempReallyExtended, sizeof(TExtended80Rec));
            {$ELSE}
            {$IFDEF CPUX64}
              Result := False;
            {$ELSE}
              WriteData(p^.textended, sizeof(tbtExtended));
            {$ENDIF}
            {$ENDIF}
          end;
          {$ELSE}
          WriteData(p^.textended, sizeof(tbtExtended));
          {$ENDIF}
        end;
      btCurrency: WriteData(p^.tcurrency, sizeof(tbtCurrency));
      btChar: WriteData(p^.tchar, SizeOf(TbtChar));
      btAnsiChar: WriteData(p^.tchar, 1);
      btSet:
        begin
          // set bytes are stored densely in the tstring buffer (accessed as
          // PByteArray), so Length() in chars equals the set's byte size
          WriteData(tbtString(p^.tstring)[1], Length(tbtString(p^.tstring)));
        end;
      btString:
        begin
          WriteLong(Length(tbtString(p^.tstring)));
          if Length(tbtString(p^.tstring)) > 0 then
            WriteData(tbtString(p^.tstring)[1], Length(tbtString(p^.tstring))*SizeOf(TbtChar));
        end;
      btAnsiString:
        begin
          WriteLong(Length(TbtAnsiString(p^.tstring)));
          WriteData(TbtAnsiString(p^.tstring)[1], Length(TbtAnsiString(p^.tstring)));
        end;
      btenum:
        WriteData(p^.tu32, TPSEnumType(p^.FType).OrdSize);
      bts8,btu8: WriteData(p^.tu8, SizeOf(tbtu8));
      bts16,btu16: WriteData(p^.tu16, SizeOf(tbtu16));
      bts32,btu32,btProcPtr: WriteData(p^.tu32, SizeOf(tbtu32));
      {$IFNDEF PS_NOINT64}
      bts64: WriteData(p^.ts64, SizeOf(tbts64));
      btU64: WriteData(p^.tu64, SizeOf(tbtu64));
      {$ENDIF}
      {$IFDEF DEBUG_INT3}
      else
          asm int 3; end;
      {$ENDIF DEBUG_INT3}
      end;
    end;

    function WriteAttributes(attr: TPSAttributes): Boolean;
    var
      i, j: Longint;
    begin
      Result := True;

      WriteLong(attr.Count);
      for i := 0 to Attr.Count -1 do
      begin
        j := Length(attr[i].FAttribType.Name);
        WriteLong(j);
        WriteData(Attr[i].FAttribType.Name[1], j*SizeOf(TbtChar));
        WriteLong(Attr[i].Count);
        for j := 0 to Attr[i].Count -1 do
        begin
          if not WriteAttributeValue(Attr[i][j]) then begin
            Result := False;
            exit;
          end;
        end;
      end;
    end;

    function WriteTypes: Boolean;
    var
      l, n: Longint;
      bt: TPSBaseType;
      x: TPSType;
      s: tbtString;
      FExportName: tbtString;
      Items: TPSList;
      procedure WriteTypeNo(TypeNo: Cardinal);
      begin
        WriteData(TypeNo, 4);
      end;
    begin
      Result := True;

      Items := TPSList.Create;
      try
        for l := 0 to FCurrUsedTypeNo -1 do
          Items.Add(nil);
        for l := 0 to FTypes.Count -1 do
        begin
          x := FTypes[l];
          if x.Used then
            Items[x.FinalTypeNo] := x;
        end;
        for l := 0 to Items.Count - 1 do
        begin
          x := Items[l];
          if x.FExportName then
            FExportName := x.Name
          else
            FExportName := '';
          if (x.BaseType = btExtClass) and (x is TPSUndefinedClassType) then
          begin
            x := GetTypeCopyLink(TPSUndefinedClassType(x).ExtClass.SelfType);
          end;
          bt := x.BaseType;
          if (x.BaseType = btType) or (x.BaseType = btNotificationVariant) then
          begin
            bt := btU32;
          end else
          if (x.BaseType = btEnum) then
            bt := TPSEnumType(x).OrdBaseType;
          if FExportName <> '' then
          begin
            WriteByte(bt + 128);
          end
          else
            WriteByte(bt);
{$IFNDEF PS_NOINTERFACES} if x.BaseType = btInterface then
          begin
            WriteData(TPSInterfaceType(x).Intf.Guid, Sizeof(TGuid));
          end else {$ENDIF} if x.BaseType = btClass then
          begin
            WriteLong(Length(TPSClassType(X).Cl.FClassName));
            WriteData(TPSClassType(X).Cl.FClassName[1], Length(TPSClassType(X).Cl.FClassName)*SizeOf(TbtChar));
          end else
          if (x.BaseType = btProcPtr) then
          begin
            s := DeclToBits(TPSProceduralType(x).ProcDef);
            WriteLong(Length(s));
            WriteData(s[1], Length(s)*SizeOf(TbtChar));
          end else
          if (x.BaseType = btSet) then
          begin
            WriteLong(TPSSetType(x).BitSize);
          end else
          if (x.BaseType = btArray) or (x.basetype = btStaticArray) then
          begin
            WriteLong(TPSArrayType(x).ArrayTypeNo.FinalTypeNo);
            if (x.baseType = btstaticarray) then begin
              WriteLong(TPSStaticArrayType(x).Length);
              WriteLong(TPSStaticArrayType(x).StartOffset);      //<-additional StartOffset
            end;
          end else if x.BaseType = btRecord then
          begin
            n := TPSRecordType(x).RecValCount;
            WriteData( n, 4);
            for n := 0 to TPSRecordType(x).RecValCount - 1 do
              WriteTypeNo(TPSRecordType(x).RecVal(n).FType.FinalTypeNo);
            if Length(TPSRecordType(x).Variants) = 0 then
              WriteLong(Ord(TPSRecordType(x).IsPacked)) // build 24: 0 aligned, 1 packed
            else
            begin
              { 2 or 3: a variant record, aligned or packed, the structure of its variant parts after }
              WriteLong(2 + Ord(TPSRecordType(x).IsPacked));
              WriteLong(Length(TPSRecordType(x).Variants));
              for n := 0 to High(TPSRecordType(x).Variants) do
                WriteLong(TPSRecordType(x).Variants[n]);
            end;
          end;
          if FExportName <> '' then
          begin
            WriteLong(Length(FExportName));
            WriteData(FExportName[1], length(FExportName)*SizeOf(TbtChar));
          end;
          if not WriteAttributes(x.Attributes) then
          begin
            Result := False;
            exit;
          end;
        end;
      finally
        Items.Free;
      end;
    end;

    procedure WriteVars;
    var
      l,j : Longint;
      x: TPSVar;
    begin
      for l := 0 to FVars.Count - 1 do
      begin
        x := FVars[l];
        if x.SaveAsPointer then
        begin
          for j := FTypes.count -1 downto 0 do
          begin
            if TPSType(FTypes[j]).BaseType = btPointer then
            begin
              WriteLong(TPSType(FTypes[j]).FinalTypeNo);
              break;
            end;
          end;
        end else
          WriteLong(x.FType.FinalTypeNo);
        if x.exportname <> '' then
        begin
          WriteByte( 1);
          WriteLong(Length(X.ExportName));
          WriteData( X.ExportName[1], length(X.ExportName)*SizeOf(TbtChar));
        end else
          WriteByte( 0);
      end;
    end;

    function WriteProcs: Boolean;
    var
      l, k, n: Longint;
      xp: TPSProcedure;
      xo: TPSInternalProcedure;
      xe: TPSExternalProcedure;
      s: tbtString;
      att: Byte;
    begin
      Result := True;
      for l := 0 to FProcs.Count - 1 do
      begin
        xp := FProcs[l];
        if xp.Attributes.Count <> 0 then att := 4 else att := 0;
        if xp.ClassType = TPSInternalProcedure then
        begin
          xo := TPSInternalProcedure(xp);
          xo.OutputDeclPosition := Length(FOutput);
          WriteByte(att or 2); // exported
          WriteLong(0); // offset is unknown at this time
          WriteLong(0); // length is also unknown at this time
          { an overload after the first is exported as Name$n: a host finds the
            first by the name, as ever }
          s := xo.Name;
          if xo.Decl.Overload then
          begin
            n := 1;
            for k := 0 to l - 1 do
              if (TPSProcedure(FProcs[k]).ClassType = TPSInternalProcedure) and
                (TPSInternalProcedure(FProcs[k]).Name = xo.Name) then
                Inc(n);
            if n > 1 then
              s := s + '$' + IntToStr(n);
          end;
          WriteLong(Length(s));
          WriteData( s[1], length(s)*SizeOf(TbtChar));
          s := MakeExportDecl(xo.Decl);
          WriteLong(Length(s));
          WriteData( s[1], length(S)*SizeOf(TbtChar));
        end
        else
        begin
          xe := TPSExternalProcedure(xp);
          if xe.RegProc.ImportDecl <> '' then
          begin
            WriteByte( att or 3); // imported
            if xe.RegProc.FExportName then
            begin
              WriteByte(Length(xe.RegProc.ImportName));
              WriteData(xe.RegProc.ImportName[1], (Length(xe.RegProc.ImportName) and $FF)*SizeOf(TbtChar));
            end else begin
              WriteByte(0);
            end;
            WriteLong(Length(xe.RegProc.ImportDecl));
            WriteData(xe.RegProc.ImportDecl[1], Length(xe.RegProc.ImportDecl)*SizeOf(TbtChar));
          end else begin
            WriteByte(att or 1); // imported
            WriteByte(Length(xe.RegProc.ImportName));
            WriteData(xe.RegProc.ImportName[1], (Length(xe.RegProc.ImportName) and $FF)*SizeOf(TbtChar));
          end;
        end;
        if xp.Attributes.Count <> 0 then
          if not WriteAttributes(xp.Attributes) then begin
            Result := False;
            exit;
          end;
      end;
    end;

    procedure WriteProcs2;
    var
      l: Longint;
      L2: Cardinal;
      x: TPSProcedure;
    begin
      for l := 0 to FProcs.Count - 1 do
      begin
        x := FProcs[l];
        if x.ClassType = TPSInternalProcedure then
        begin
          if TPSInternalProcedure(x).Data = '' then
            TPSInternalProcedure(x).Data := TbtAnsiChar(Cm_R);
          L2 := Length(FOutput);
          Move(L2, FOutput[TPSInternalProcedure(x).OutputDeclPosition + 2], 4);
          // write position
          WriteData(TPSInternalProcedure(x).Data[1], Length(TPSInternalProcedure(x).Data));
          L2 := Cardinal(Length(FOutput)) - L2;
          Move(L2, FOutput[TPSInternalProcedure(x).OutputDeclPosition + 6], 4); // write length
        end;
      end;
    end;



    {$IFDEF PS_USESSUPPORT}
    function FindMainProc: Cardinal;
    var
      l: Longint;
      Proc : TPSInternalProcedure;
      ProcData : TbtAnsiString; // bytecode buffer: must stay a byte string
      Calls : Integer;

      procedure WriteProc(const aData: Longint);
      var
        l: Longint;
      begin
        {$IFDEF FPC}
        _PSAppendByteA(ProcData, cm_c);
        {$ELSE}
        ProcData := ProcData + TbtAnsiChar(cm_c);
        {$ENDIF}
        l := Length(ProcData);
        SetLength(ProcData, l + 4);
        Move(aData, ProcData[l + 1], 4);
        inc(Calls);
      end;
    begin
      ProcData := ''; Calls := 1;
      for l := 0 to FUnitInits.Count-1 do
        if (FUnitInits[l] <> nil) and
           (TPSBlockInfo(FUnitInits[l]).Proc.Data<>'') then
          WriteProc(TPSBlockInfo(FUnitInits[l]).FProcNo);

      WriteProc(FGlobalBlock.FProcNo);

      for l := FUnitFinits.Count-1 downto 0 do
        if (FUnitFinits[l] <> nil) and
           (TPSBlockInfo(FUnitFinits[l]).Proc.Data<>'') then
          WriteProc(TPSBlockInfo(FUnitFinits[l]).FProcNo);

      if Calls = 1 then begin
        Result := FGlobalBlock.FProcNo;
      end else
      begin
        Proc := NewProc('Master proc', '!MASTERPROC');
        Result := FindProc('!MASTERPROC');
        {$IFDEF FPC}
        _PSAppendByteA(ProcData, cm_R);
        Proc.data := ProcData;
        {$ELSE}
        Proc.data := Procdata + TbtAnsiChar(cm_R);
        {$ENDIF}
      end;
    end;
    {$ELSE}
    function FindMainProc: Cardinal;
    var
      l: Longint;
    begin
      for l := 0 to FProcs.Count - 1 do
      begin
        if (TPSProcedure(FProcs[l]).ClassType = TPSInternalProcedure) and
          (TPSInternalProcedure(FProcs[l]).Name = PSMainProcName) then
        begin
          Result := l;
          exit;
        end;
      end;
      Result := InvalidVal;
    end;
    {$ENDIF}

    procedure CreateDebugData;
    var
      I: Longint;
      p: TPSProcedure;
      pv: TPSVar;
      s: tbtString;
    begin
      s := #0;
      for I := 0 to FProcs.Count - 1 do
      begin
        p := FProcs[I];
        if p.ClassType = TPSInternalProcedure then
        begin
          if TPSInternalProcedure(p).Name = PSMainProcName then
            s := s + #1
          else
            s := s + TPSInternalProcedure(p).OriginalName + #1;
        end
        else
        begin
          s := s+ TPSExternalProcedure(p).RegProc.OrgName + #1;
        end;
      end;
      s := s + #0#1;
      for I := 0 to FVars.Count - 1 do
      begin
        pv := FVars[I];
        s := s + pv.OrgName + #1;
      end;
      s := s + #0;
      WriteDebugData(s);
    end;

  var                       //nvds
    MainProc : Cardinal;    //nvds
//  var
//    HDR: TPSHeader;
  begin
    Result := false;
    if @FOnBeforeOutput <> nil then
    begin
      if not FOnBeforeOutput(Self) then
        exit;
    end;
    MainProc := FindMainProc; //NvdS (need it here becose FindMainProc can create a New proc.
    CreateDebugData;

{
    //-FillChar(HDR, SizeOf(HDR), 32); // @dbg: FOutput; Length(FOutput)
    HDR.HDR := PSValidHeader;
    HDR.PSBuildNo := PSCurrentBuildNo;
    HDR.TypeCount := FCurrUsedTypeNo;
    HDR.ProcCount := FProcs.Count;
    HDR.VarCount := FVars.Count;
    HDR.MainProcNo := MainProc;
    HDR.ImportTableSize := 0;
    WriteData(HDR, SizeOf(HDR));
}

    WriteLong(PSValidHeader);
    WriteLong(PSCurrentBuildNo);
    WriteLong(FCurrUsedTypeNo);
    WriteLong(FProcs.Count);
    WriteLong(FVars.Count);
    WriteLong(MainProc);  //nvds
    WriteLong(0);
    if not WriteTypes or not WriteProcs then
      exit;
    WriteVars;
    WriteProcs2;

    Result := true;
  end;

  function CheckExports: Boolean;
  var
    i: Longint;
    p: TPSProcedure;
  begin
    if @FOnExportCheck = nil then
    begin
      result := true;
      exit;
    end;
    Result := True;
    for i := 0 to FProcs.Count -1 do
    begin
      p := FProcs[I];
      if p.ClassType = TPSInternalProcedure then
      begin
        if not FOnExportCheck(Self, TPSInternalProcedure(p), MakeDecl(TPSInternalProcedure(p).Decl)) then
        begin
          Result := false;
//          exit; // Do not exit immediately. Apply OnExportCheck on all procedures even if 1st fail the check
        end;
      end;
    end;
//    Result := True;
  end;

  function DoConstBlock: Boolean;
  var
    COrgName: tbtString;
    CTemp, CValue: PIFRVariant;
    Cp: TPSConstant;
    TokenPos, TokenRow, TokenCol: Integer;
  begin
    FParser.Next;
    repeat
      if FParser.CurrTokenID <> CSTI_Identifier then
      begin
        MakeError('', ecIdentifierExpected, '');
        Result := False;
        Exit;
      end;
      TokenPos := FParser.CurrTokenPos;
      TokenRow := FParser.Row;
      TokenCol := FParser.Col;
      COrgName := FParser.OriginalToken;
      { another module's type is hidden by it, its own module's is the name
        declared twice }
      if IsDuplicate(FastUpperCase(COrgName), [dcVars, dcProcs, dcConsts])
         {$IFDEF PS_USESSUPPORT} or _TypeDeclaredInModule(Self, FastUpperCase(COrgName), fModule){$ENDIF} then
      begin
        MakeError('', ecDuplicateIdentifier, COrgName);
        Result := False;
        exit;
      end;
      FParser.Next;
      if FParser.CurrTokenID <> CSTI_Equal then
      begin
        MakeError('', ecIsExpected, '');
        Result := False;
        Exit;
      end;
      FParser.Next;
      CValue := ReadConstant(FParser, CSTI_SemiColon);
      if CValue = nil then
      begin
        Result := False;
        Exit;
      end;
      if FParser.CurrTokenID <> CSTI_Semicolon then
      begin
        DisposeVariant(CValue);
        MakeError('', ecSemicolonExpected, '');
        Result := False;
        exit;
      end;
      cp := TPSConstant.Create;
      cp.Orgname := COrgName;
      cp.Name := FastUpperCase(COrgName);
      {$IFDEF PS_USESSUPPORT}
      cp.DeclareUnit:=fModule;
      {$ENDIF}
      cp.DeclarePos := TokenPos;
      cp.DeclareRow := TokenRow;
      cp.DeclareCol := TokenCol;
      New(CTemp);
      InitializeVariant(CTemp, CValue.FType);
      CopyVariantContents(cvalue, CTemp);
      cp.Value := CTemp;
      cp.FRealText := FConstRealText;
      { a literal's text comes with an Extended value (RealTextOf) }
      if FConstRealText <> '' then
        cp.FRealTextValue := CTemp.textended;
      FConstants.Add(cp);
      DisposeVariant(CValue);
      FParser.Next;
    until FParser.CurrTokenId <> CSTI_Identifier;
    Result := True;
  end;

  function ProcessUses: Boolean;
  var
    {$IFNDEF PS_USESSUPPORT}
    FUses: TIfStringList;
    {$ENDIF}
    I: Longint;
    s: tbtString;
    {$IFDEF PS_USESSUPPORT}
    Parse: Boolean;
    ParseUnit: tbtString;
    ParserPos: TPSPascalParser;
    ParserIsUnit: Boolean;
    ParserUnit: TPSUnit;
    ParserInCompile: Integer;
    lUsesModule: tbtString;
    lUsesParser: TPSPascalParser;
    {$ENDIF}
    lRaised: Boolean;
  begin
    FParser.Next;
    {$IFNDEF PS_USESSUPPORT}
    FUses := TIfStringList.Create;
    { in the form the parser gives a unit's name, so that `uses System` finds it }
    FUses.Add('SYSTEM');
    {$ENDIF}
    repeat
      if FParser.CurrTokenID <> CSTI_Identifier then
      begin
        MakeError('', ecIdentifierExpected, '');
        {$IFNDEF PS_USESSUPPORT}
        FUses.Free;
        {$ENDIF}
        Result := False;
        exit;
      end;
      s := FParser.GetToken;
      {$IFDEF PS_USESSUPPORT}
      Parse:=true;
      {$ENDIF}
      for i := 0 to FUses.Count -1 do
      begin
        if FUses[I] = s then
        begin
          {$IFNDEF PS_USESSUPPORT}
          MakeError('', ecDuplicateIdentifier, s);
          FUses.Free;
          Result := False;
          exit;
          {$ELSE}
          Parse:=false;
          {$ENDIF}
        end;
      end;
    {$IFDEF PS_USESSUPPORT}
      if fUnits.GetUnit(S).HasUses(fModule) then
      begin
        MakeError('', ecCrossReference, s);
        Result := False;
        exit;
      end;

      fUnit.AddUses(S);

      if Parse then
      begin
        FUses.Add(s);
        if @FOnUses <> nil then
        begin
          {$IFDEF PS_USESSUPPORT}
          { what a unit's compilation changes, to give back when it fails or raises:
            an exception out of it leaves its nesting counted, which would send
            the next compilation into the nested branch }
          OldFileName:=fModule;
          ParserPos:=FParser;
          ParserIsUnit:=FIsUnit;
          ParserUnit:=fUnit;
          ParserInCompile:=fInCompile;
          {$ENDIF}
          {$IFDEF PS_USESSUPPORT}
          { what the host does with this parser current -- its finder, its
            own work after the unit compiled -- is this module's; the unit's
            uses clause asks in its turn, so the pair before is given back
            on every way out }
          lUsesModule := fUsesModule;
          lUsesParser := fUsesParser;
          fUsesModule := OldFileName;
          fUsesParser := ParserPos;
          {$ENDIF}
          lRaised := False;
          try
            {$IFDEF PS_USESSUPPORT}
            fModule:=FParser.OriginalToken;
            ParseUnit:=FParser.OriginalToken;
            {$ENDIF}
            if not OnUses(Self, FParser.GetToken) then
            begin
              {$IFNDEF PS_USESSUPPORT}
              FUses.Free;
              {$ELSE}
              { a unit that did not compile leaves its own parser behind }
              if FParser <> ParserPos then
                FParser.Free;
              FParser:=ParserPos;
              FIsUnit:=ParserIsUnit;
              fUnit:=ParserUnit;
              fInCompile:=ParserInCompile;
              fModule:=OldFileName;
              fUsesModule := lUsesModule;
              fUsesParser := lUsesParser;
              MakeError(OldFileName, ecUnitNotFoundOrContainsErrors, ParseUnit);
              {$ENDIF}
              Result := False;
              exit;
            end;
            {$IFDEF PS_USESSUPPORT}
            fModule:=OldFileName;
            fUsesModule := lUsesModule;
            fUsesParser := lUsesParser;
            {$ENDIF}
          except
            on e: Exception do
            begin
              {$IFDEF PS_USESSUPPORT}
              fUsesModule := lUsesModule;
              fUsesParser := lUsesParser;
              { raised before the unit's own text was read: the place is the
                caller's uses clause }
              if FParser = ParserPos then
                fModule:=OldFileName;
              {$ENDIF}
              MakeError('', ecCustomError, tbtstring(e.Message));
              {$IFNDEF PS_USESSUPPORT}
              FUses.Free;
              {$ELSE}
              if FParser <> ParserPos then
                FParser.Free;
              FParser:=ParserPos;
              FIsUnit:=ParserIsUnit;
              fUnit:=ParserUnit;
              fInCompile:=ParserInCompile;
              fModule:=OldFileName;
              {$ENDIF}
              lRaised := True;
            end;
          end;
          { left after the handler: Delphi XE3 to XE5 for Win64 keep the exception object of a handler left by a jump }
          if lRaised then
          begin
            Result := False;
            exit;
          end;
        end;
      end;
      {$ELSE}
      MakeError('', ecUnknownIdentifier, S);
      Result := False;
      exit;
      {$ENDIF}
      FParser.Next;
      if FParser.CurrTokenID = CSTI_Semicolon then break
      else if FParser.CurrTokenId <> CSTI_Comma then
      begin
        MakeError('', ecSemicolonExpected, '');
        Result := False;
        {$IFNDEF PS_USESSUPPORT}
        FUses.Free;
        {$ENDIF}
        exit;
      end;
      FParser.Next;
    until False;
    {$IFNDEF PS_USESSUPPORT}
    FUses.Free;
    {$ENDIF}
    FParser.next;
    Result := True;
  end;

var
  Proc: TPSProcedure;
  {$IFDEF PS_USESSUPPORT}
  Block : TPSBlockInfo; //nvds
  {$ENDIF}
begin
  Result := False;
  FLoopStackDepth := -1;

  {$IFDEF PS_USESSUPPORT}
  if fInCompile=0 then
  begin
  {$ENDIF}
    FUnitName := '';
    FCurrUsedTypeNo := 0;
    FIsUnit := False;
    Clear;
    FParserHadError := False;
    FParser.SetText(s);
    FAttributeTypes := TPSList.Create;
    FProcs := TPSList.Create;
    FConstants := TPSList.Create;
    FVars := TPSList.Create;
    FTypes := TPSList.Create;
    FRegProcs := TPSList.Create;
    FClasses := TPSList.Create;

    {$IFDEF PS_USESSUPPORT}
    FUnitInits := TPSList.Create; //nvds
    FUnitFinits:= TPSList.Create; //nvds

    FUses:=TIFStringList.Create;
    FUnits:=TPSUnitList.Create;
    {$ENDIF}
  {$IFNDEF PS_NOINTERFACES}  FInterfaces := TPSList.Create;{$ENDIF}

    FGlobalBlock := TPSBlockInfo.Create(nil);
    FGlobalBlock.SubType := tMainBegin;

    FGlobalBlock.Proc := NewProc(PSMainProcNameOrg, PSMainProcName);
    FGlobalBlock.ProcNo := FindProc(PSMainProcName);

    {$IFDEF PS_USESSUPPORT}
    OldFileName:=fModule;
    fModule:='System';
    { in the form the parser gives a unit's name, so that `uses System` finds it }
    FUses.Add('SYSTEM');
    {$ENDIF}
    {$IFNDEF PS_NOSTANDARDTYPES}
    DefineStandardTypes;
    DefineStandardProcedures;
  {$ENDIF}
    if @FOnUses <> nil then
    begin
      lRaised := False;
      try
        if not OnUses(Self, 'SYSTEM') then
        begin
          {$IFDEF PS_USESSUPPORT}
          fModule:=OldFileName;
          {$ENDIF}
          Cleanup;
          exit;
        end;
      except
        on e: Exception do
        begin
          MakeError('', ecCustomError, tbtstring(e.Message));
          { the module is the main script's again, for this and every later
            compilation }
          {$IFDEF PS_USESSUPPORT}
          fModule:=OldFileName;
          {$ENDIF}
          Cleanup;
          lRaised := True;
        end;
      end;
      { left after the handler: Delphi XE3 to XE5 for Win64 keep the exception object of a handler left by a jump }
      if lRaised then
        exit;
    end;
  {$IFDEF PS_USESSUPPORT}
    fModule:=OldFileName;
    OldParser:=nil;
    OldUnit:=nil;
    OldIsUnit:=false; // defaults
  end
  else
  begin
    OldParser:=FParser;
    OldIsUnit:=FIsUnit;
    { the text a uses clause names is a unit's, with or without its unit header:
      a headerless text would take the kind of the file that uses it, and from
      the program its block would join the program's own, which then never runs }
    FIsUnit:=True;
    OldUnit:=fUnit;
    FParser:=TPSPascalParser.Create;
    FParser.OnParserError := ParserError;
    FParser.SetText(s);
  end;

  fUnit:=fUnits.GetUnit(fModule);

  inc(fInCompile);
  {$ENDIF}

  Position := csStart;
  repeat
    if FParser.CurrTokenId = CSTI_EOF then
    begin
      if FParserHadError then
      begin
        Cleanup;
        exit;
      end;
      if FAllowNoEnd then
        Break
      else
      begin
        MakeError('', ecUnexpectedEndOfFile, '');
        Cleanup;
        exit;
      end;
    end;
    if (FParser.CurrTokenId = CSTII_Program) and (Position = csStart) then
    begin
      {$IFDEF PS_USESSUPPORT}
      if fInCompile>1 then
      begin
        MakeError('', ecNotAllowed, 'program');
        Cleanup;
        exit;
      end;
      {$ENDIF}
      Position := csProgram;
      FParser.Next;
      if FParser.CurrTokenId <> CSTI_Identifier then
      begin
        MakeError('', ecIdentifierExpected, '');
        Cleanup;
        exit;
      end;
      FParser.Next;
      if FParser.CurrTokenId <> CSTI_Semicolon then
      begin
        MakeError('', ecSemicolonExpected, '');
        Cleanup;
        exit;
      end;
      FParser.Next;
    end else
    if (Fparser.CurrTokenID = CSTII_Implementation) and ((Position = csinterface) or (position = csInterfaceUses)) then
    begin
      Position := csImplementation;
      FParser.Next;
    end else
    if (Fparser.CurrTokenID = CSTII_Interface) and (Position = csUnit) then
    begin
      Position := csInterface;
      FParser.Next;
    end else
    if (FParser.CurrTokenId = CSTII_Unit) and (Position = csStart) and (FAllowUnit) then
    begin
      Position := csUnit;
      FIsUnit := True;
      FParser.Next;
      if FParser.CurrTokenId <> CSTI_Identifier then
      begin
        MakeError('', ecIdentifierExpected, '');
        Cleanup;
        exit;
      end;
      if fInCompile = 1 then
        FUnitName := FParser.OriginalToken;
      FParser.Next;
      if FParser.CurrTokenId <> CSTI_Semicolon then
      begin
        MakeError('', ecSemicolonExpected, '');
        Cleanup;
        exit;
      end;
      FParser.Next;
    end
    else if (FParser.CurrTokenID = CSTII_Uses) and ((Position < csuses) or (Position = csInterface)) then
    begin
      if (Position = csInterface) or (Position =csInterfaceUses)
        then Position := csInterfaceUses
        else Position := csUses;
      if not ProcessUses then
      begin
         Cleanup;
        exit;
      end;
    end else if (FParser.CurrTokenId = CSTII_Procedure) or
      (FParser.CurrTokenId = CSTII_Function) or (FParser.CurrTokenID = FAttributesOpenTokenID) then
    begin
      if (Position = csInterface) or (position = csInterfaceUses) then
      begin
        if not ProcessFunction(True, nil) then
        begin
          Cleanup;
          exit;
        end;
      end else begin
        Position := csUses;
        if not ProcessFunction(False, nil) then
        begin
          Cleanup;
          exit;
        end;
      end;
    end
    else if (FParser.CurrTokenId = CSTII_Label) then
    begin
      if (Position = csInterface) or (Position =csInterfaceUses)
        then Position := csInterfaceUses
        else Position := csUses;
      if not ProcessLabel(FGlobalBlock.Proc) then
      begin
        Cleanup;
        exit;
      end;
    end
    else if (FParser.CurrTokenId = CSTII_Var) then
    begin
      if (Position = csInterface) or (Position =csInterfaceUses)
        then Position := csInterfaceUses
        else Position := csUses;
      if not DoVarBlock(nil) then
      begin
        Cleanup;
        exit;
      end;
    end
    else if (FParser.CurrTokenId = CSTII_Const) then
    begin
      if (Position = csInterface) or (Position =csInterfaceUses)
        then Position := csInterfaceUses
        else Position := csUses;
      if not DoConstBlock then
      begin
        Cleanup;
        exit;
      end;
    end
    else if (FParser.CurrTokenId = CSTII_Type) then
    begin
      if (Position = csInterface) or (Position =csInterfaceUses)
        then Position := csInterfaceUses
        else Position := csUses;
      if not DoTypeBlock(FParser) then
      begin
        Cleanup;
        exit;
      end;
    end
    else if (FParser.CurrTokenId = CSTII_Begin)
      {$IFDEF PS_USESSUPPORT}
             or ((FParser.CurrTokenID = CSTII_initialization) and FIsUnit) {$ENDIF}  then //nvds
    begin
      {$IFDEF PS_USESSUPPORT}
      if FIsUnit then
      begin
        Block := TPSBlockInfo.Create(nil); //nvds
        Block.SubType := tUnitInit;        //nvds
        Block.Proc := NewProc(PSMainProcNameOrg+'_'+fModule, FastUpperCase(PSMainProcName+'_'+fModule)); //nvds
        Block.ProcNo := FindProc(PSMainProcName+'_'+fModule);  //nvds
        Block.Proc.DeclareUnit:= fModule;
        Block.Proc.DeclarePos := FParser.CurrTokenPos;
        Block.Proc.DeclareRow := FParser.Row;
        Block.Proc.DeclareCol := FParser.Col;
        Block.Proc.Use;
        FUnitInits.Add(Block);
        if ProcessSub(Block) then
        begin
          if (Fparser.CurrTokenId = CSTI_EOF) THEN break;
        end
        else
        begin
          Cleanup;
          exit;
        end;
      end
      else
      begin
        FGlobalBlock.Proc.DeclareUnit:= fModule;
      {$ENDIF}
        FGlobalBlock.Proc.DeclarePos := FParser.CurrTokenPos;
        FGlobalBlock.Proc.DeclareRow := FParser.Row;
        FGlobalBlock.Proc.DeclareCol := FParser.Col;
        if ProcessSub(FGlobalBlock) then
        begin
          break;
        end
        else
        begin
          Cleanup;
          exit;
        end;
      {$IFDEF PS_USESSUPPORT}
      end;
      {$ENDIF}
    end
    {$IFDEF PS_USESSUPPORT}
    else if ((FParser.CurrTokenID = CSTII_finalization) and FIsUnit) then //NvdS
    begin
      Block := TPSBlockInfo.Create(nil);
      Block.SubType := tUnitFinish;
      Block.Proc := NewProc('!Finish_'+fModule, '!FINISH_'+FastUppercase(fModule));
      Block.ProcNo := FindProc('!FINISH_'+FastUppercase(fModule));
      Block.Proc.DeclareUnit:= fModule;

      Block.Proc.DeclarePos := FParser.CurrTokenPos;
      Block.Proc.DeclareRow := FParser.Row;
      Block.Proc.DeclareCol := FParser.Col;
      Block.Proc.use;
      FUnitFinits.Add(Block);
      if ProcessSub(Block) then
      begin
        break;
      end else begin
        Cleanup;
        Result :=  False; //Cleanup;
        exit;
      end;
    end
    {$endif}
    else if (Fparser.CurrTokenId = CSTII_End) and (FAllowNoBegin or FIsUnit) then
    begin
      FParser.Next;
      if FParser.CurrTokenID <> CSTI_Period then
      begin
        MakeError('', ecPeriodExpected, '');
        Cleanup;
        exit;
      end;
      break;
    end else
    begin
      MakeError('', ecBeginExpected, '');
      Cleanup;
      exit;
    end;
  until False;

  {$IFDEF PS_USESSUPPORT}
  dec(fInCompile);
  if fInCompile=0 then
  begin
  {$ENDIF}
    if not ProcessLabelForwards(FGlobalBlock.Proc) then
    begin
      Cleanup;
      exit;
    end;
    // NVDS: Do we need to check here also do a ProcessLabelForwards() for each Initialisation/finalization block?

    for i := 0 to FProcs.Count -1 do
    begin
      Proc := FProcs[I];
      if (Proc.ClassType = TPSInternalProcedure) and (TPSInternalProcedure(Proc).Forwarded) then
      begin
        with MakeError({$IFDEF PS_USESSUPPORT}TPSInternalProcedure(Proc).DeclareUnit{$ELSE}''{$ENDIF},
          ecUnsatisfiedForward, TPSInternalProcedure(Proc).Name) do
        begin
          FPosition := TPSInternalProcedure(Proc).DeclarePos;
          FRow := TPSInternalProcedure(Proc).DeclareRow;
          FCol := TPSInternalProcedure(Proc).DeclareCol;
        end;
        Cleanup;
        Exit;
      end;
    end;
    if not CheckExports then
    begin
      Cleanup;
      exit;
    end;
    for i := 0 to FVars.Count -1 do
    begin
      if not TPSVar(FVars[I]).Used then
      begin
        with MakeHint({$IFDEF PS_USESSUPPORT}TPSVar(FVars[I]).DeclareUnit{$ELSE}''{$ENDIF}, ehVariableNotUsed, TPSVar(FVars[I]).Name) do
        begin
          FPosition := TPSVar(FVars[I]).DeclarePos;
          FRow := TPSVar(FVars[I]).DeclareRow;
          FCol := TPSVar(FVars[I]).DeclareCol;
        end;
      end;
    end;

    Result := MakeOutput;
    Cleanup;
  {$IFDEF PS_USESSUPPORT}
  end
  else
  begin
    fParser.Free;
    fParser:=OldParser;
    fIsUnit:=OldIsUnit;
    fUnit:=OldUnit;
    result:=true;
  end;
  {$ENDIF}
end;

procedure TPSPascalCompiler.ReleaseCompileState;
var
  I: Longint;
  PT: TPSType;
begin
  { released once: a second Cleanup finds nothing }
  if FGlobalBlock = nil then
    Exit;
  { the release completes even when the host's event raises: the exception
    then goes on, with nothing of the compilation left for the next one }
  try
    if @FOnBeforeCleanup <> nil then
      FOnBeforeCleanup(Self);        // no reason it actually read the result of this call
  finally
    FGlobalBlock.Free;
    FGlobalBlock := nil;

    for I := 0 to FRegProcs.Count - 1 do
      TObject(FRegProcs[I]).Free;
    FRegProcs.Free;
    FRegProcs := nil;
    for i := 0 to FConstants.Count -1 do
    begin
      TPSConstant(FConstants[I]).Free;
    end;
    Fconstants.Free;
    Fconstants := nil;
    for I := 0 to FVars.Count - 1 do
    begin
      TPSVar(FVars[I]).Free;
    end;
    FVars.Free;
    FVars := nil;
    for I := 0 to FProcs.Count - 1 do
      TPSProcedure(FProcs[I]).Free;
    FProcs.Free;
    FProcs := nil;
{$IFNDEF PS_NOINTERFACES}
    for i := FInterfaces.Count -1 downto 0 do
      TPSInterface(FInterfaces[i]).Free;
    FInterfaces.Free;
    FInterfaces := nil;
{$ENDIF}

    for i := FClasses.Count -1 downto 0 do
    begin
      TPSCompileTimeClass(FClasses[I]).Free;
    end;
    FClasses.Free;
    FClasses := nil;
    { the types after the classes and interfaces: a default of a method's parameter is a value of its type,
      which DisposeVariant reads (a class's Assign(...; AOperator: TListAssignOp = laCopy) read a freed type,
      and Delphi 7's heap had used its memory again) }
    //reverse free types: a custom type's attribute value type may point to a base type
    for I := FTypes.Count - 1 downto 0 do
    begin
      PT := FTypes[I];
      pt.Free;
    end;
    FTypes.Free;
    FTypes := nil;
    for i := FAttributeTypes.Count -1 downto 0 do
    begin
      TPSAttributeType(FAttributeTypes[i]).Free;
    end;
    FAttributeTypes.Free;
    FAttributeTypes := nil;

    {$IFDEF PS_USESSUPPORT}
    for I := 0 to FUnitInits.Count - 1 do        //nvds
    begin                                        //nvds
      TPSBlockInfo(FUnitInits[I]).free;          //nvds
    end;                                         //nvds
    FUnitInits.Free;                             //nvds
    FUnitInits := nil;                           //
    for I := 0 to FUnitFinits.Count - 1 do       //nvds
    begin                                        //nvds
      TPSBlockInfo(FUnitFinits[I]).free;         //nvds
    end;                                         //nvds
    FUnitFinits.Free;                            //
    FUnitFinits := nil;                          //

    FreeAndNil(fUnits);
    FreeAndNil(FUses);
    fInCompile:=0;
    {$ENDIF}

    { the lists of a loop an exception left while it compiled: a Break or
      Continue of the next compilation must find no loop }
    FBreakOffsets.Free;
    FBreakOffsets := nil;
    FContinueOffsets.Free;
    FContinueOffsets := nil;
    FTryCount := 0;
    FExceptFinallyCount := 0;
  end;
end;

constructor TPSPascalCompiler.Create;
begin
  inherited Create;
  FParser := TPSPascalParser.Create;
  FParser.OnParserError := ParserError;
  FAutoFreeList := TPSList.Create;
  FOutput := '';
  FAllowDuplicateRegister := true;
  {$IFDEF PS_USESSUPPORT}
  FAllowUnit := true;
  {$ENDIF}
  FMessages := TPSList.Create;
  FAttributesOpenTokenID := CSTI_OpenBlock;
  FAttributesCloseTokenID := CSTI_CloseBlock;
  FOnAddFunction := nil;  
  FOnAddType := nil;
  FOnAddGlobalVar := nil;
  {$IF NOT Defined( PS_NOINT64 ) AND NOT Defined( PS_NOUINT64 )}
  FExecIs64Bit := {$IFDEF CPUX64} True {$ELSE} False {$ENDIF};
  {$IFEND}
end;

destructor TPSPascalCompiler.Destroy;
begin
  Clear;
  FAutoFreeList.Free;

  FMessages.Free;
  FParser.Free;
  inherited;
end;

function TPSPascalCompiler.GetOutput(var s: TbtAnsiString): Boolean;
begin
  Result := Length(FOutput) <> 0;
  if Result then
    S := FOutput;
end;

function TPSPascalCompiler.GetMsg(l: Longint): TPSPascalCompilerMessage;
begin
  Result := FMessages[l];
end;

function TPSPascalCompiler.GetMsgCount: Longint;
begin
  Result := FMessages.Count;
end;

procedure TPSPascalCompiler.DefineStandardTypes;
var
  i: Longint;
begin
  AddType('Byte', btU8);
  AddTypeCopyN('UCHAR', 'Byte');
  FDefaultBoolType := AddTypeS('Boolean', '(False, True)');
  FDefaultBoolType.ExportName := True;
  with TPSEnumType(AddType('LongBool', btEnum)) do
  begin
    HighValue := 2147483647; // make sure it's gonna be a 4 byte var
    ExportName := True;
  end;
  with TPSEnumType(AddType('WordBool', btEnum)) do
  begin
    HighValue := 65535; // make sure it's gonna be a 2 byte var
    ExportName := True;
  end;
  with TPSEnumType(AddType('ByteBool', btEnum)) do
  begin
    HighValue := 255; // make sure it's gonna be a 1 byte var
    ExportName := True;
  end;

  // PS_NATIVESTRINGS: Char/PChar/string match the host compiler's native types
  // (Delphi 2009+ = Unicode) and the Ansi type names keep real Ansi semantics
  // via their own base types; without it btChar/btString/btPChar ARE Ansi
  {$IF DEFINED(PS_NATIVESTRINGS) AND DEFINED(UNICODE) AND NOT DEFINED(PS_NOWIDESTRING)}
  AddType('AnsiChar', btAnsiChar);
  AddType('AnsiString', btAnsiString);
  AddType('PAnsiChar', btPAnsiChar);
  {$ELSE}
  AddType('AnsiChar', btChar);
  AddType('AnsiString', btString);
  AddType('PAnsiChar', btPChar);
  {$IFEND}
  AddTypeCopyN('RawByteString', 'AnsiString');
  AddTypeCopyN('UTF8String', 'AnsiString');

  {$IFNDEF PS_NOWIDESTRING}
  AddType('WideChar', btWideChar);
  AddType('WideString', btWideString);
  AddType('UnicodeString', btUnicodeString);
  AddType('PWideChar', btPWideChar);
  {$ENDIF}

  {$IF DEFINED(PS_NATIVESTRINGS) AND DEFINED(UNICODE) AND NOT DEFINED(PS_NOWIDESTRING)}
  AddType('Char', btWideChar);
  AddType('string', btUnicodeString);
  AddType('PChar', btPWideChar);
  {$ELSE}
  AddTypeCopyN('Char', 'AnsiChar');
  AddTypeCopyN('string', 'AnsiString');
  AddTypeCopyN('PChar', 'PAnsiChar');
  {$IFEND}
  AddTypeCopyN('NativeChar', 'Char');
  AddTypeCopyN('NativeString', 'string');
  AddTypeCopyN('NativePChar', 'PChar');

  AddType('tbtString', btString);
  {$IFNDEF PS_NOWIDESTRING}
  AddType('tbtWideString', btWideString);
  AddType('tbtUnicodeString', btUnicodeString);
  {$ENDIF}

  AddTypeS('TBytes', 'array of Byte');
  FAnyString := AddType('AnyString', btString);
  FAnyMethod := AddTypeS('AnyMethod', 'procedure');

  at2ut(AddType('___Pointer', btPointer));

  AddType('ShortInt', btS8);

  AddType('Word', btU16);
  AddTypeCopyN('USHORT', 'Word');
  AddType('SmallInt', btS16);
  AddTypeCopyN('SHORT', 'SmallInt');

  AddType('LongInt', btS32);
  AddTypeCopyN('LONG', 'LongInt');

  AddType('LongWord', btU32);
  AddTypeCopyN('Integer', 'LongInt');
  AddTypeCopyN('FixedInt', 'LongInt');
  AddTypeCopyN('Cardinal', 'LongWord');
  AddTypeCopyN('UINT', 'LongWord');
  AddTypeCopyN('ULONG', 'LongWord');
  AddTypeCopyN('ULONG32', 'LongWord');

  {$IFNDEF PS_NOINT64}
  AddType('Int64', btS64);
  AddTypeCopyN('LONG64', 'Int64');
  AddTypeCopyN('LONGLONG', 'Int64');
  {$ENDIF}

  {$IFNDEF PS_NOUINT64}
  AddType('UInt64', btU64);
  AddTypeCopyN('ULONG64', 'UInt64');
  AddTypeCopyN('ULONGLONG', 'UInt64');
  AddTypeCopyN('DWORDLONG', 'UInt64');
  {$ENDIF}

  {$IFDEF CPUX64}
    {$IFNDEF PS_NOUINT64}
    AddTypeCopyN('NativeUInt', 'UInt64');
    FPointerType := AddType('Pointer', btU64);
    {$ELSE}
    {$IFNDEF PS_NOINT64}
    AddTypeCopyN('NativeUInt', 'Int64');
    FPointerType := AddType('Pointer', btS64);
    {$ELSE}
    AddTypeCopyN('NativeUInt', 'LongWord');
    FPointerType := AddType('Pointer', btU32);
    {$ENDIF PS_NOINT64}
    {$ENDIF PS_NOUINT64}

    {$IFNDEF PS_NOINT64}
    AddTypeCopyN('NativeInt', 'Int64');
    {$ELSE}
    AddTypeCopyN('NativeInt', 'LongInt');
    {$ENDIF PS_NOINT64}
  {$ELSE}
  AddTypeCopyN('NativeInt', 'LongInt');
  AddTypeCopyN('NativeUInt', 'LongWord');
  FPointerType := AddType('Pointer', btU32);
  {$ENDIF}
  {$IF defined(FPC) and defined(UNIX)}
  AddTypeCopyN('THandle', 'LongInt'); { Free Pascal outside Windows: a file descriptor, a Longint }
  {$ELSE}
  AddTypeCopyN('THandle', 'NativeUInt');
  {$IFEND}

  AddType('Single', btSingle);
  AddType('Double', btDouble);
  AddType('Extended', btExtended);
  AddType('Currency', btCurrency);
  AddType('Variant', btVariant);
  AddType('!NotificationVariant', btNotificationVariant);
  for i := FTypes.Count -1 downto 0 do AT2UT(FTypes[i]);
  TPSArrayType(AddType('TVariantArray', btArray)).ArrayTypeNo := FindType('Variant');

  with AddFunction('function Assigned(I: LongInt): Boolean;') do
  begin
    Name := '!ASSIGNED';
  end;

  with AddFunction('procedure _T(Name: tbtString; V: Variant);', True{Silent}) do
  begin
    Name := '!NOTIFICATIONVARIANTSET';
  end;
  with AddFunction('function _T(Name: tbtString): Variant;', True{Silent}) do
  begin
    Name := '!NOTIFICATIONVARIANTGET';
  end;
end;


function TPSPascalCompiler.FindType(const Name: tbtString): TPSType;
var
  i, n: Longint;
  RName: tbtString;
begin
  if FProcs = nil then begin Result := nil; exit;end;
  RName := Fastuppercase(Name);
  n := makehash(rname);
  for i := FTypes.Count - 1 downto 0 do
  begin
    Result := FTypes.Data[I];
    if (Result.NameHash = n) and (Result.name = rname) then
    begin
      Result := GetTypeCopyLink(Result);
      exit;
    end;
  end;
  result := nil;
end;

function TPSPascalCompiler.AddConstant(const Name: tbtString; FType: TPSType): TPSConstant;
var
  pc: TPSConstant;
  val: PIfRVariant;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);

  FType := GetTypeCopyLink(FType);
  if FType = nil then
    Raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterConst, [name]);

  if not(AllowDuplicateRegister) and IsDuplicate(FastUpperCase(Name),[dcProcs, dcVars, dcConsts]) then
      Raise EPSCompilerException.CreateFmt(RPS_DuplicateIdent, [Name]);

  pc := TPSConstant.Create;
  pc.OrgName := name;
  pc.Name := FastUppercase(name);
  pc.DeclarePos:=InvalidVal;
  {$IFDEF PS_USESSUPPORT}
  pc.DeclareUnit:=fModule;
  {$ENDIF}
  New(Val);
  InitializeVariant(Val, FType);
  pc.Value := Val;
  FConstants.Add(pc);
  result := pc;
end;

function TPSPascalCompiler.ReadAttributes(Dest: TPSAttributes): Boolean;
var
  Att: TPSAttributeType;
  at: TPSAttribute;
  varp: PIfRVariant;
  h, i: Longint;
  s: tbtString;
begin
  if FParser.CurrTokenID <> FAttributesOpenTokenID then begin Result := true; exit; end;
  FParser.Next;
  if FParser.CurrTokenID <> CSTI_Identifier then
  begin
    MakeError('', ecIdentifierExpected, '');
    Result := False;
    exit;
  end;
  s := FParser.GetToken;
  h := MakeHash(s);
  att := nil;
  for i := FAttributeTypes.count -1 downto 0 do
  begin
    att := FAttributeTypes[i];
    if (att.FNameHash = h) and (att.FName = s) then
      Break;
    att := nil;
  end;
  if att = nil then
  begin
    MakeError('', ecUnknownIdentifier, FParser.OriginalToken);
    Result := False;
    exit;
  end;
  FParser.Next;
  i := 0;
  at := Dest.Add(att);
  {$IFDEF PS_USESSUPPORT}
  at.DeclareUnit:=fModule;
  {$ENDIF}
  at.DeclarePos := FParser.CurrTokenPos;
  at.DeclareRow := FParser.Row;
  at.DeclareCol := FParser.Col;
  while (i < att.FieldCount) and att.Fields[i].Hidden do
  begin
    at.AddValue(NewVariant(at2ut(att.Fields[i].FieldType)));
    inc(i);
  end;
  if FParser.CurrTokenId <> CSTI_OpenRound then
  begin
    MakeError('', ecOpenRoundExpected, '');
    Result := False;
    exit;
  end;
  FParser.Next;
  if i < Att.FieldCount then
  begin
    while i < att.FieldCount do
    begin
      varp := ReadConstant(FParser, CSTI_CloseRound);
      if varp = nil then
      begin
        Result := False;
        exit;
      end;
      { the value is written with its type's number, which only a used type
        has, and a type reference with the number of the type it names }
      varp.FType := at2ut(varp.FType);
      if varp.FType.BaseType = btType then
        varp.ttype := at2ut(varp.ttype);
      at.AddValue(varp);
      if not IsCompatibleType(Att.Fields[i].FieldType, varp.FType, False) then
      begin
        MakeError('', ecTypeMismatch, '');
        Result := False;
        exit;
      end;
      Inc(i);
      while (i < Att.FieldCount) and (att.Fields[i].Hidden)  do
      begin
        at.AddValue(NewVariant(at2ut(att.Fields[i].FieldType)));
        inc(i);
      end;
      if i >= Att.FieldCount then
      begin
        break;
      end else
      begin
        if FParser.CurrTokenID <> CSTI_Comma then
        begin
          MakeError('', ecCommaExpected, '');
          Result := False;
          exit;
        end;
      end;
      FParser.Next;
    end;
  end;
  if FParser.CurrTokenID <> CSTI_CloseRound then
  begin
    MakeError('', ecCloseRoundExpected, '');
    Result := False;
    exit;
  end;
  FParser.Next;
  if FParser.CurrTokenID <> FAttributesCloseTokenID then
  begin
    MakeError('', ecUnClosedAttributes, '');
    Result := False;
    exit;
  end;
  FParser.Next;
  Result := True;
end;

type
  TConstOperation = class
  private
    FDeclPosition, FDeclRow, FDeclCol: Cardinal;
  public
    property DeclPosition: Cardinal read FDeclPosition write FDeclPosition;
    property DeclRow: Cardinal read FDeclRow write FDeclRow;
    property DeclCol: Cardinal read FDeclCol write FDeclCol;
    procedure SetPos(Parser: TPSPascalParser);
  end;

  TUnConstOperation = class(TConstOperation)
  private
    FOpType: TPSUnOperatorType;
    FVal1: TConstOperation;
  public
    property OpType: TPSUnOperatorType read FOpType write FOpType;
    property Val1: TConstOperation read FVal1 write FVal1;

    destructor Destroy; override;
  end;

  TBinConstOperation = class(TConstOperation)
  private
    FOpType: TPSBinOperatorType;
    FVal2: TConstOperation;
    FVal1: TConstOperation;
  public
    property OpType: TPSBinOperatorType read FOpType write FOpType;
    property Val1: TConstOperation read FVal1 write FVal1;
    property Val2: TConstOperation read FVal2 write FVal2;

    destructor Destroy; override;
  end;

  TConstData = class(TConstOperation)
  private
    FData: PIfRVariant;
    { a real literal's text, as for TPSValueData }
    FRealText: tbtString;
  public
    property Data: PIfRVariant read FData write FData;
    destructor Destroy; override;
  end;


function TPSPascalCompiler.IsBoolean(aType: TPSType): Boolean;
begin
  Result := (AType = FDefaultBoolType)
    or (AType.Name = 'LONGBOOL')
    or (AType.Name = 'WORDBOOL')
    or (AType.Name = 'BYTEBOOL');
end;


function TPSPascalCompiler.ReadConstant(FParser: TPSPascalParser; StopOn: TPSPasToken): PIfRVariant;

  function ReadExpression: TConstOperation; forward;
  function ReadTerm: TConstOperation; forward;
  function ReadFactor: TConstOperation;
  var
    NewVar: TConstOperation;
    NewVarU: TUnConstOperation;
    function GetConstantIdentifier: PIfRVariant;
    var
      p: TPSConstant;
      lRank: Longint;
    begin
      p := _NearestConstant(Self, FParser.GetToken, lRank);
      if (p <> nil) and (lRank >= _NearestRank(Self, FParser.GetToken)) and
         not _LocalOrParamNamed(FDeclaringProc, FParser.GetToken) then
      begin
        New(Result);
        if FInEnumValue and (p.Value.FType.BaseType = btEnum) then
        begin
          { the value of a member: one before it is its ordinal, as in Delphi (xC = xB * 2) }
          InitializeVariant(Result, FindBaseType(btS32));
          Result.ts32 := p.Value.ts32;
        end else
        begin
          InitializeVariant(Result, p.Value.FType);
          CopyVariantContents(P.Value, Result);
        end;
        TConstData(NewVar).FRealText := _ConstantRealText(p);
        FParser.Next;
        exit;
      end;
      MakeError('', ecUnknownIdentifier, FParser.OriginalToken);
      Result := nil;
    end;
  begin
    case fParser.CurrTokenID of
      CSTII_Not:
      begin
        FParser.Next;
        NewVar := ReadFactor;
        if NewVar = nil then
        begin
          Result := nil;
          exit;
        end;
        NewVarU := TUnConstOperation.Create;
        NewVarU.OpType := otNot;
        NewVarU.Val1 := NewVar;
        NewVar := NewVarU;
      end;
      CSTI_Minus:
      begin
        FParser.Next;
        if FParser.CurrTokenId in [CSTI_HexInt, CSTI_Integer] then
        begin
          { See CSTI_HexInt, CSTI_Integer below }
          NewVar := TConstData.Create;
          NewVar.SetPos(FParser);
          TConstData(NewVar).Data := ReadInteger(tbtString('-') + FParser.GetToken);
          if TConstData(NewVar).Data = nil then
          begin
            NewVar.Free;
            Result := nil;
            exit;
          end;
          FParser.Next;
        end else begin
          NewVar := ReadTerm;
          if NewVar = nil then
          begin
            Result := nil;
            exit;
          end;
          NewVarU := TUnConstOperation.Create;
          NewVarU.OpType := otMinus;
          NewVarU.Val1 := NewVar;
          NewVar := NewVarU;
        end;
      end;
      CSTI_OpenRound:
        begin
          FParser.Next;
          NewVar := ReadExpression;
          if NewVar = nil then
          begin
            Result := nil;
            exit;
          end;
          if FParser.CurrTokenId <> CSTI_CloseRound then
          begin
            NewVar.Free;
            Result := nil;
            MakeError('', ecCloseRoundExpected, '');
            exit;
          end;
          FParser.Next;
        end;
      CSTI_Char, CSTI_String:
        begin
          NewVar := TConstData.Create;
          NewVar.SetPos(FParser);
          TConstData(NewVar).Data := ReadString;
          if TConstData(NewVar).Data = nil then
          begin
            NewVar.Free;
            Result := nil;
            exit;
          end;
        end;
      CSTI_HexInt, CSTI_Integer:
        begin
          { Also see CSTI_Minus above }
          NewVar := TConstData.Create;
          NewVar.SetPos(FParser);
          TConstData(NewVar).Data := ReadInteger(FParser.GetToken);
          if TConstData(NewVar).Data = nil then
          begin
            NewVar.Free;
            Result := nil;
            exit;
          end;
          FParser.Next;
        end;
      CSTI_Real:
        begin
          NewVar := TConstData.Create;
          NewVar.SetPos(FParser);
          TConstData(NewVar).Data := ReadReal(FParser.GetToken);
          TConstData(NewVar).FRealText := FParser.GetToken;
          FParser.Next;
        end;
      CSTI_Identifier:
        begin
          NewVar := TConstData.Create;
          NewVar.SetPos(FParser);
          TConstData(NewVar).Data := GetConstantIdentifier;
          if TConstData(NewVar).Data = nil then
          begin
            NewVar.Free;
            Result := nil;
            exit;
          end
        end;
    else
      begin
        MakeError('', ecSyntaxError, '');
        Result := nil;
        exit;
      end;
    end; {case}
    Result := NewVar;
  end; // ReadFactor

  function ReadTerm: TConstOperation;
  var
    F1, F2: TConstOperation;
    F: TBinConstOperation;
    Token: TPSPasToken;
    Op: TPSBinOperatorType;
  begin
    F1 := ReadFactor;
    if F1 = nil then
    begin
      Result := nil;
      exit;
    end;
    while FParser.CurrTokenID in [CSTI_Multiply, CSTI_Divide, CSTII_Div, CSTII_Mod, CSTII_And, CSTII_Shl, CSTII_Shr] do
    begin
      Token := FParser.CurrTokenID;
      FParser.Next;
      F2 := ReadFactor;
      if f2 = nil then
      begin
        f1.Free;
        Result := nil;
        exit;
      end;
      case Token of
        CSTI_Multiply: Op := otMul;
        CSTI_Divide: Op := otDiv;
        CSTII_Div: Op := otIntDiv;
        CSTII_mod: Op := otMod;
        CSTII_and: Op := otAnd;
        CSTII_shl: Op := otShl;
        CSTII_shr: Op := otShr;
      else
        Op := otAdd;
      end;
      F := TBinConstOperation.Create;
      f.Val1 := F1;
      f.Val2 := F2;
      f.OpType := Op;
      f1 := f;
    end;
    Result := F1;
  end;  // ReadTerm

  function ReadSimpleExpression: TConstOperation;
  var
    F1, F2: TConstOperation;
    F: TBinConstOperation;
    Token: TPSPasToken;
    Op: TPSBinOperatorType;
  begin
    F1 := ReadTerm;
    if F1 = nil then
    begin
      Result := nil;
      exit;
    end;
    while FParser.CurrTokenID in [CSTI_Plus, CSTI_Minus, CSTII_Or, CSTII_Xor] do
    begin
      Token := FParser.CurrTokenID;
      FParser.Next;
      F2 := ReadTerm;
      if f2 = nil then
      begin
        f1.Free;
        Result := nil;
        exit;
      end;
      case Token of
        CSTI_Plus: Op := otAdd;
        CSTI_Minus: Op := otSub;
        CSTII_or: Op := otOr;
        CSTII_xor: Op := otXor;
      else
        Op := otAdd;
      end;
      F := TBinConstOperation.Create;
      f.Val1 := F1;
      f.Val2 := F2;
      f.OpType := Op;
      f1 := f;
    end;
    Result := F1;
  end;


  function ReadExpression: TConstOperation;
  var
    F1, F2: TConstOperation;
    F: TBinConstOperation;
    Token: TPSPasToken;
    Op: TPSBinOperatorType;
  begin
    F1 := ReadSimpleExpression;
    if F1 = nil then
    begin
      Result := nil;
      exit;
    end;
    while FParser.CurrTokenID in [ CSTI_GreaterEqual, CSTI_LessEqual, CSTI_Greater, CSTI_Less, CSTI_Equal, CSTI_NotEqual] do
    begin
      Token := FParser.CurrTokenID;
      FParser.Next;
      F2 := ReadSimpleExpression;
      if f2 = nil then
      begin
        f1.Free;
        Result := nil;
        exit;
      end;
      case Token of
        CSTI_GreaterEqual: Op := otGreaterEqual;
        CSTI_LessEqual: Op := otLessEqual;
        CSTI_Greater: Op := otGreater;
        CSTI_Less: Op := otLess;
        CSTI_Equal: Op := otEqual;
        CSTI_NotEqual: Op := otNotEqual;
      else
        Op := otAdd;
      end;
      F := TBinConstOperation.Create;
      f.Val1 := F1;
      f.Val2 := F2;
      f.OpType := Op;
      f1 := f;
    end;
    Result := F1;
  end;  // ReadExpression


  function EvalConst(P: TConstOperation): PIfRVariant;
  var
    p1, p2: PIfRVariant;
  begin
    result := nil;
    if p is TBinConstOperation then
    begin
      p1 := EvalConst(TBinConstOperation(p).Val1);
      if p1 = nil then begin Result := nil; exit; end;
      p2 := EvalConst(TBinConstOperation(p).Val2);
      if p2 = nil then begin DisposeVariant(p1); Result := nil; exit; end;
      if not PreCalc(False, 0, p1, 0, p2, TBinConstOperation(p).OpType, p.DeclPosition, p.DeclRow, p.DeclCol) then
      begin
        DisposeVariant(p1);
        DisposeVariant(p2);
//        MakeError('', ecTypeMismatch, '');
        result := nil;
        exit;
      end;
      DisposeVariant(p2);
      Result := p1;
    end else if p is TUnConstOperation then
    begin
      with TUnConstOperation(P) do
      begin
        p1 := EvalConst(Val1);
        if p1 = nil then begin Result := nil; exit; end;
        case OpType of
          otNot:
            case p1.FType.BaseType of
              btEnum:
                begin
                  if IsBoolean(p1.FType) then
                  begin
                    { the whole value, as in the previous entry }
                    p1.tu32 := Ord(p1.tu32 = 0);
                  end else
                  begin
                    MakeError('', ecTypeMismatch, '');
                    DisposeVariant(p1);
                    Result := nil;
                    exit;
                  end;
                end;
              { computed as an Integer, as Delphi does a constant: not Byte(1) is -2 }
              btU8:
                begin
                  p1.ts32 := not Longint(p1.tu8);
                  p1.FType := at2ut(FindBaseType(btS32));
                end;
              btU16:
                begin
                  p1.ts32 := not Longint(p1.tu16);
                  p1.FType := at2ut(FindBaseType(btS32));
                end;
              btU32: p1.tu32 := not p1.tu32;
              bts8: p1.ts8 := not p1.ts8;
              bts16: p1.ts16 := not p1.ts16;
              bts32: p1.ts32 := not p1.ts32;
              {$IFNDEF PS_NOINT64}
              bts64: p1.ts64 := not p1.ts64;
              {$ENDIF}
              {$IFNDEF PS_NOINT64}
              btu64: p1.tu64 := not p1.tu64;
              {$ENDIF}
            else
              begin
                MakeError('', ecTypeMismatch, '');
                DisposeVariant(p1);
                exit;
              end;
            end;
          otMinus:
            case p1.FType.BaseType of
              { a negated unsigned constant is signed, as in the previous entry }
              btU8:
                begin
                  p1.ts32 := -Longint(p1.tu8);
                  p1.FType := FindBaseType(bts32);
                end;
              btU16:
                begin
                  p1.ts32 := -Longint(p1.tu16);
                  p1.FType := FindBaseType(bts32);
                end;
              {$IFNDEF PS_NOINT64}
              btU32:
                begin
                  p1.ts64 := -Int64(p1.tu32);
                  p1.FType := FindBaseType(bts64);
                end;
              {$ELSE}
              btU32: p1.tu32 := -p1.tu32;
              {$ENDIF}
              { a negated ShortInt or SmallInt constant is an Integer, as in the previous entry }
              bts8:
                begin
                  p1.ts32 := -Longint(p1.ts8);
                  p1.FType := FindBaseType(bts32);
                end;
              bts16:
                begin
                  p1.ts32 := -Longint(p1.ts16);
                  p1.FType := FindBaseType(bts32);
                end;
              { the negation of the least Integer or Int64 is refused, as in the previous entry }
              bts32:
                begin
                  if p1.ts32 = Low(Longint) then
                  begin
                    MakeError('', ecCustomError, tbtstring(RPS_ConstantOverflow));
                    DisposeVariant(p1);
                    Result := nil;
                    exit;
                  end;
                  p1.ts32 := -p1.ts32;
                end;
              {$IFNDEF PS_NOINT64}
              bts64:
                begin
                  if p1.ts64 = Low(Int64) then
                  begin
                    MakeError('', ecCustomError, tbtstring(RPS_ConstantOverflow));
                    DisposeVariant(p1);
                    Result := nil;
                    exit;
                  end;
                  p1.ts64 := -p1.ts64;
                end;
              {$ENDIF}
              {$IFNDEF PS_NOUINT64}
              { the negation of a UInt64 other than 0 is refused, as in the previous entry }
              btU64:
                begin
                  if p1.tu64 <> 0 then
                  begin
                    MakeError('', ecCustomError, tbtstring(RPS_ConstantOverflow));
                    DisposeVariant(p1);
                    Result := nil;
                    exit;
                  end;
                end;
              {$ENDIF}
              btDouble: p1.tdouble := - p1.tDouble;
              btSingle: p1.tsingle := - p1.tsingle;
              btCurrency:
                begin
                  { the negation of the minimum, which only a host's constant can hold, is refused, as in
                    the previous entry }
                  if PInt64(@p1.tcurrency)^ = Low(Int64) then
                  begin
                    MakeError('', ecCustomError, tbtstring(RPS_ConstantOverflow));
                    DisposeVariant(p1);
                    Result := nil;
                    exit;
                  end;
                  p1.tcurrency := - p1.tcurrency;
                end;
              btExtended: p1.textended := - p1.textended;
            else
              begin
                MakeError('', ecTypeMismatch, '');
                DisposeVariant(p1);
                exit;
              end;
            end;
        else
          begin
            DisposeVariant(p1);
            exit;
          end;
        end;
      end;
      Result := p1;
    end else
    begin
      if ((p as TConstData).Data.FType.BaseType = btString)
      and (length(tbtstring((p as TConstData).Data.tstring)) =1) then
      begin
        New(p1);
        InitializeVariant(p1, FindBaseType(btChar));
        p1.tchar := tbtstring((p as TConstData).Data.tstring)[1];
        Result := p1;
      end else begin
        New(p1);
        InitializeVariant(p1, (p as TConstData).Data.FType);
        CopyVariantContents((p as TConstData).Data, p1);
        Result := p1;
      end;
    end;
  end;

var
  Val: TConstOperation;

  { the text of the real literal aOp is, negated as often as aOp negates it;
    '' for any other expression }
  function RealTextOf(aOp: TConstOperation): tbtString;
  begin
    if aOp is TConstData then
      Result := TConstData(aOp).FRealText
    else if (aOp is TUnConstOperation) and (TUnConstOperation(aOp).OpType = otMinus) then
      Result := _NegatedRealText(RealTextOf(TUnConstOperation(aOp).Val1))
    else
      Result := '';
  end;

begin
  FConstRealText := '';
  Val := ReadExpression;
  if val = nil then
  begin
    Result := nil;
    exit;
  end;
  Result := EvalConst(Val);
  if Result <> nil then
    FConstRealText := RealTextOf(Val);
  Val.Free;
end;

procedure TPSPascalCompiler.WriteDebugData(const s: tbtString);
begin
  {$IFDEF FPC}
  _PSAppendBytes(FDebugOutput, s);
  {$ELSE}
  FDebugOutput := FDebugOutput + s;
  {$ENDIF}
end;

function TPSPascalCompiler.GetDebugOutput(var s: tbtString): Boolean;
begin
  Result := Length(FDebugOutput) <> 0;
  if Result then
    S := FDebugOutput;
end;

function TPSPascalCompiler.AddUsedFunction(var Proc: TPSInternalProcedure): Cardinal;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  Proc := TPSInternalProcedure.Create;
  FProcs.Add(Proc);
  Result := FProcs.Count - 1;
end;

{$IFNDEF PS_NOINTERFACES}
const
  IUnknown_Guid: TGuid = (D1: 0; d2: 0; d3: 0; d4: ($c0,00,00,00,00,00,00,$46));
  {$IFDEF MSWINDOWS}
  IDispatch_Guid: Tguid = (D1: $20400; D2: $0; D3: $0; D4:($C0, $0, $0, $0, $0, $0, $0, $46));
  {$ENDIF}

{ True for an interface type that is IUnknown in all but name: of the IUnknown GUID, with no method besides
  IUnknown's three -- IUnknown, IInterface, and an interface declared as either without methods
  (a library's own base interface, for one).  In Delphi each of them is IUnknown. }
function IsUnknownInterfaceType(p: TPSType): Boolean;
var
  Intf: TPSInterface;
  Count: Longint;
begin
  Result := False;
  if (p = nil) or (p.ClassType <> TPSInterfaceType) then
    exit;
  Intf := TPSInterfaceType(p).FIntf;
  if (Intf = nil) or not IsEqualGUID(Intf.FGuid, IUnknown_Guid) then
    exit;
  Count := 0;
  while Intf <> nil do
  begin
    Inc(Count, Intf.FItems.Count);
    Intf := Intf.FInheritedFrom;
  end;
  Result := Count = 3;
end;
{$ENDIF}

{ The group of names the engine declares one Delphi type under (DefineStandardTypes): 1 the string types,
  2 the signed and 3 the unsigned native-size integers; 0 for any other type. }
function ScriptAliasGroup(t: TPSType): Integer;
begin
  if (t.Name = 'STRING') or (t.Name = 'NATIVESTRING') or (t.Name = 'ANSISTRING') or (t.Name = 'TBTSTRING') or
    (t.Name = 'UNICODESTRING') or (t.Name = 'WIDESTRING') then
    Result := 1
  else if (t.Name = 'CHAR') or (t.Name = 'WIDECHAR') then
    Result := 4
  else if (t.Name = 'PCHAR') or (t.Name = 'PWIDECHAR') then
    Result := 5
  else if (t.Name = 'NATIVEINT') or (t.Name = 'LONGINT') or (t.Name = 'INT64') then
    Result := 2
  else if (t.Name = 'NATIVEUINT') or (t.Name = 'LONGWORD') or (t.Name = 'UINT64') then
    Result := 3
  else
    Result := 0;
end;

{ True when t1 and t2 are one type to Delphi, as a var or out parameter and a procedural type's parameters
  and result require: one script type or aliases of it; two interface types that are each IUnknown in all
  but name; two names the engine declares one Delphi type under -- string and NativeString with
  UnicodeString (Delphi 2009 on) or AnsiString and tbtString (before), AnsiString and tbtString, WideString
  and UnicodeString where tbtWideString and tbtUnicodeString are one type (WIDESTRING_EQUAL_UNICODESTRING:
  Delphi before 2009, and Free Pascal where its WideString is its UnicodeString), NativeInt and NativeUInt
  with the integer types of their size; or
  two dynamic arrays whose element types are one type.  An open array parameter's type ('!' names) and
  AnyString stay types of their own: a call passes them otherwise. }
function IsSameScriptType(t1, t2: TPSType): Boolean;
begin
  if (t1 <> nil) and (t1.BaseType = btTypeCopy) then
    t1 := TPSTypeLink(t1).LinkTypeNo;
  if (t2 <> nil) and (t2.BaseType = btTypeCopy) then
    t2 := TPSTypeLink(t2).LinkTypeNo;
  Result := t1 = t2;
  if Result or (t1 = nil) or (t2 = nil) then
    exit;
{$IFNDEF PS_NOINTERFACES}
  if IsUnknownInterfaceType(t1) and IsUnknownInterfaceType(t2) then
  begin
    Result := True;
    exit;
  end;
{$ENDIF}
  if (t1.ClassType = TPSType) and (t2.ClassType = TPSType) then
  begin
    if (ScriptAliasGroup(t1) <> 0) and (ScriptAliasGroup(t1) = ScriptAliasGroup(t2)) then
      Result := (t1.BaseType = t2.BaseType){$IFDEF WIDESTRING_EQUAL_UNICODESTRING}{$IFNDEF PS_NOWIDESTRING} or
        ((t1.BaseType in [btWideString, btUnicodeString]) and (t2.BaseType in [btWideString, btUnicodeString])){$ENDIF}{$ENDIF}
        { a wide script string is btString here, one type with UnicodeString }
        {$IF SizeOf(TbtChar) = 2} or ((t1.BaseType in [btString, btUnicodeString]) and (t2.BaseType in [btString, btUnicodeString])) or ((t1.BaseType in [btChar, btWideChar]) and (t2.BaseType in [btChar, btWideChar])) or ((t1.BaseType in [btPChar, btPWideChar]) and (t2.BaseType in [btPChar, btPWideChar])){$IFEND};
  end
  else if (t1.ClassType = TPSArrayType) and (t2.ClassType = TPSArrayType) and (Copy(t1.Name, 1, 1) <> '!') and
    (Copy(t2.Name, 1, 1) <> '!') and (TPSArrayType(t1).ArrayTypeNo <> nil) and (TPSArrayType(t2).ArrayTypeNo <> nil) then
    Result := IsSameScriptType(TPSArrayType(t1).ArrayTypeNo, TPSArrayType(t2).ArrayTypeNo);
end;

procedure TPSPascalCompiler.DefineStandardProcedures;
var
  p: TPSRegProc;
begin
  { The following needs to be in synch in these 3 functions:
    -UPSCompiler.TPSPascalCompiler.DefineStandardProcedures
    -UPSRuntime.DefProc
    -UPSRuntime.TPSExec.RegisterStandardProcs
  }
  {$IFNDEF PS_NOINT64}
  AddFunction('function IntToStr(I: Int64): string;');
  AddFunction('function UIntToStr(I: UInt64): string;');
  {$ELSE}
  AddFunction('function IntToStr(I: Integer): string;');
  AddFunction('function UIntToStr(I: Cardinal): string;');
  {$ENDIF}
  AddFunction('function StrToInt(S: string): LongInt;');
  AddFunction('function StrToIntDef(S: string; def: LongInt): LongInt;');
  AddFunction('function Copy(S: AnyString; iFrom, iCount: LongInt): AnyString;');
  AddFunction('function Pos(SubStr, S: AnyString): LongInt;');
  AddFunction('procedure Delete(var S: AnyString; iFrom, iCount: LongInt);');
  AddFunction('procedure Insert(S: AnyString; var s2: AnyString; iPos: LongInt);');
  AddFunction('function GetArrayLength: Integer;', True{Silent}).Decl.AddParam.OrgName := 'Arr';
  p := AddFunction('procedure SetArrayLength;', True{Silent});
  with P.Decl.AddParam do
  begin
    OrgName := 'arr';
    Mode := pmInOut;
  end;
  with P.Decl.AddParam do
  begin
    OrgName := 'count';
    aType := FindBaseType(btS32);
  end;
  AddFunction('function StrGet(var S: string; I: Integer): Char;');
  AddFunction('function StrGet2(S: string; I: Integer): Char;');
  AddFunction('procedure StrSet(C: Char; I: Integer; var S: string);');
  {$IFNDEF PS_NOWIDESTRING}
  AddFunction('function WStrGet(var S: AnyString; I: Integer): WideChar;');
  AddFunction('procedure WStrSet(C: AnyString; I: Integer; var S: AnyString);');
  {$ENDIF}
  AddFunction('function AnsiUpperCase(S: string): string;');
  AddFunction('function AnsiLowerCase(S: string): string;');
  AddFunction('function UpperCase(S: AnyString): AnyString;');
  AddFunction('function LowerCase(S: AnyString): AnyString;');
  AddFunction('function Trim(S: AnyString): AnyString;');
  AddFunction('function Length: Integer;', True{Silent}).Decl.AddParam.OrgName := 'S';
  with AddFunction('procedure SetLength;', True{Silent}).Decl do
  begin
    with AddParam do
    begin
      OrgName:='s';
      Mode:=pmInOut;
    end;
    with AddParam do
    begin
      OrgName:='NewLength';
      aType:=FindBaseType(btS32);  //Integer
    end;
  end;
  with AddFunction('procedure FillChar;', True{Silent}).Decl do
  begin
    with AddParam do
    begin
      OrgName:='s';
      Mode:=pmInOut;
    end;
    with AddParam do
    begin
      OrgName:='Length';
      aType:=FindBaseType(btS32);  //Integer
    end;
    with AddParam do
    begin
      OrgName:='Char';
      aType:=FindBaseType(btS32);  //Integer
    end;
  end;
  {$IF NOT Defined( PS_NOINT64 )}
  FLowProc := AddFunction('function Low: Int64;', True{Silent});
  FLowProc.Decl.AddParam.OrgName := 'X';
  FHighProc := AddFunction('function High: Int64;', True{Silent});
  FHighProc.Decl.AddParam.OrgName := 'X';
  {$ELSEIF NOT Defined( PS_NOUINT64 )}
  FLowProc := AddFunction('function Low: UInt64;', True{Silent});
  FLowProc.Decl.AddParam.OrgName := 'X';
  FHighProc := AddFunction('function High: UInt64;', True{Silent});
  FHighProc.Decl.AddParam.OrgName := 'X';
  {$ELSE}
  FLowProc := AddFunction('function Low: Integer;', True{Silent});
  FLowProc.Decl.AddParam.OrgName := 'X';
  FHighProc := AddFunction('function High: Integer;', True{Silent});
  FHighProc.Decl.AddParam.OrgName := 'X';
  {$IFEND}
  with AddFunction('procedure Dec;', True{Silent}).Decl do begin
    with AddParam do
    begin
      OrgName:='x';
      Mode:=pmInOut;
    end;
  end;
  with AddFunction('procedure Inc;', True{Silent}).Decl do begin
    with AddParam do
    begin
      OrgName:='x';
      Mode:=pmInOut;
    end;
  end;
  FIncludeProc := AddFunction('procedure Include;', True{Silent});
  with FIncludeProc.Decl do begin
    with AddParam do
    begin
      OrgName:='s';
      Mode:=pmInOut;
    end;
    with AddParam do
    begin
      OrgName:='m';
      Mode:=pmIn;
    end;
  end;
  FExcludeProc := AddFunction('procedure Exclude;', True{Silent});
  with FExcludeProc.Decl do begin
    with AddParam do
    begin
      OrgName:='s';
      Mode:=pmInOut;
    end;
    with AddParam do
    begin
      OrgName:='m';
      Mode:=pmIn;
    end;
  end;
  AddFunction('function Sin(E: Extended): Extended;');
  AddFunction('function Cos(E: Extended): Extended;');
  AddFunction('function Sqrt(E: Extended): Extended;');
  {$IFNDEF PS_NOINT64}
  { an Int64, as Delphi's Round and Trunc return: a LongInt lost the high half of a value past 2^31 }
  AddFunction('function Round(E: Extended): Int64;');
  AddFunction('function Trunc(E: Extended): Int64;');
  {$ELSE}
  AddFunction('function Round(E: Extended): LongInt;');
  AddFunction('function Trunc(E: Extended): LongInt;');
  {$ENDIF}
  AddFunction('function Int(E: Extended): Extended;');
  AddFunction('function Pi: Extended;');
  AddFunction('function Abs(E: Extended): Extended;');
  AddFunction('function StrToFloat(S: string): Extended;');
  AddFunction('function FloatToStr(E: Extended): string;');
  AddFunction('function PadL(S: AnyString; I: LongInt): AnyString;');
  AddFunction('function PadR(S: AnyString; I: LongInt): AnyString;');
  AddFunction('function PadZ(S: AnyString; I: LongInt): AnyString;');
  {$IFNDEF PS_NOWIDESTRING}
  { the character as an AnyString: a WideChar arrives as a wide string and keeps its character, as with
    Delphi's WideChar overload, and a Char as an AnsiString, converted through the code page as with the ANSI
    overload -- a Char parameter narrowed a WideChar, and a WideChar parameter took a Char by its ordinal }
  FReplicateProc := AddFunction('function Replicate(C: AnyString; I: LongInt): string;');
  FStringOfCharProc := AddFunction('function StringOfChar(C: AnyString; I: LongInt): string;');
  {$ELSE}
  AddFunction('function Replicate(C: Char; I: LongInt): string;');
  AddFunction('function StringOfChar(C: Char; I: LongInt): string;');
  {$ENDIF}
  AddTypeS('TVarType', 'Word');
  AddConstantN('varEmpty', 'Word').Value.tu16 := varempty;
  AddConstantN('varNull', 'Word').Value.tu16 := varnull;
  AddConstantN('varSmallInt', 'Word').Value.tu16 := varsmallint;
  AddConstantN('varInteger', 'Word').Value.tu16 := varinteger;
  AddConstantN('varSingle', 'Word').Value.tu16 := varsingle;
  AddConstantN('varDouble', 'Word').Value.tu16 := vardouble;
  AddConstantN('varCurrency', 'Word').Value.tu16 := varcurrency;
  AddConstantN('varDate', 'Word').Value.tu16 := vardate;
  AddConstantN('varOleStr', 'Word').Value.tu16 := varolestr;
  AddConstantN('varDispatch', 'Word').Value.tu16 := vardispatch;
  AddConstantN('varError', 'Word').Value.tu16 := varerror;
  AddConstantN('varBoolean', 'Word').Value.tu16 := varboolean;
  AddConstantN('varVariant', 'Word').Value.tu16 := varvariant;
  AddConstantN('varUnknown', 'Word').Value.tu16 := varunknown;
{$IFDEF DELPHI6UP}
  AddConstantN('varShortInt', 'Word').Value.tu16 := varshortint;
  AddConstantN('varByte', 'Word').Value.tu16 := varbyte;
  AddConstantN('varWord', 'Word').Value.tu16 := varword;
  AddConstantN('varLongWord', 'Word').Value.tu16 := varlongword;
  AddConstantN('varInt64', 'Word').Value.tu16 := varint64;
{$ENDIF}
{$IFDEF DELPHI2009UP}
  AddConstantN('varUInt64', 'Word').Value.tu16 := varUInt64;
{$ENDIF}
{$IFDEF DELPHI5UP}
  AddConstantN('varStrArg', 'Word').Value.tu16 := varstrarg;
  AddConstantN('varAny', 'Word').Value.tu16 := varany;
{$ENDIF}
  AddConstantN('varString', 'Word').Value.tu16 := varstring;
  AddConstantN('varTypeMask', 'Word').Value.tu16 := vartypemask;
  AddConstantN('varArray', 'Word').Value.tu16 := vararray;
  AddConstantN('varByRef', 'Word').Value.tu16 := varByRef;
{$IFDEF UNICODE}
  AddConstantN('varUString', 'Word').Value.tu16 := varUString;
{$ENDIF}
  AddDelphiFunction('function Unassigned: Variant;');
  AddDelphiFunction('function VarIsEmpty(const V: Variant): Boolean;');
{$IFDEF DELPHI7UP}
  AddDelphiFunction('function VarIsClear(const V: Variant): Boolean;');
{$ENDIF}
  AddDelphiFunction('function Null: Variant;');
  AddDelphiFunction('function VarIsNull(const V: Variant): Boolean;');
  AddDelphiFunction('function VarType(const V: Variant): TVarType;');
  AddDelphiFunction('function VarToStr(const V : Variant): string');
  AddDelphiFunction('function VarIsArray(const A: Variant): Boolean;');
  AddDelphiFunction('function VarArrayDimCount(const A: Variant): Integer;');
  AddDelphiFunction('function VarArrayLowBound(const A: Variant; Dim: Integer): Integer;');
  AddDelphiFunction('function VarArrayHighBound(const A: Variant; Dim: Integer): Integer;');
  AddDelphiFunction('function VarArrayGet(var S: Variant; I: Integer): Variant;');
  AddDelphiFunction('procedure VarArraySet(C: Variant; I: Integer; var S: Variant);');
 addTypeS('TIFException', '(ErNoError, erCannotImport, erInvalidType, ErInternalError, '+
   'erInvalidHeader, erInvalidOpcode, erInvalidOpcodeParameter, erNoMainProc, erOutOfGlobalVarsRange, '+
    'erOutOfProcRange, ErOutOfRange, erOutOfStackRange, ErTypeMismatch, erUnexpectedEof, '+
    'erVersionError, ErDivideByZero, ErMathError,erCouldNotCallProc, erOutofRecordRange, '+
    'erOutOfMemory, erException, erNullPointerException, erNullVariantError, erInterfaceNotSupported, erCustomError)');
  AddFunction('procedure RaiseLastException;');
  AddFunction('procedure RaiseException(Ex: TIFException; Param: string);');
  AddFunction('function ExceptionType: TIFException;');
  AddFunction('function ExceptionParam: string;');
  AddFunction('function ExceptionProc: Cardinal;');
  AddFunction('function ExceptionPos: Cardinal;');
  AddFunction('function ExceptionToString(er: TIFException; Param: string): string;');
  {$IFNDEF PS_NOINT64}
  AddFunction('function StrToInt64(S: string): Int64;');
  AddFunction('function Int64ToStr(I: Int64): string;');
  AddFunction('function StrToInt64Def(S: string; def: Int64): Int64;');
  AddFunction('function StrToUInt64(S: string): UInt64;');
  AddFunction('function UInt64ToStr(I: UInt64): string;');
  AddFunction('function StrToUInt64Def(S: string; def: UInt64): UInt64;');
  {$ENDIF}
  {$IFNDEF PS_NOUINT64}
  AddFunction('function StrToUInt64(S: string): UInt64;');
  AddFunction('function UInt64ToStr(I: UInt64): string;');
  AddFunction('function StrToUInt64Def(S: string; def: UInt64): Int64;');
  {$ENDIF}

  with AddFunction('function SizeOf: LongInt;', True{Silent}).Decl.AddParam do
  begin
    OrgName := 'Data';
  end;

  AddFunction('procedure OutputDebugString(lpOutputString: string);');

  AddFunction('function ParamCount: Integer;');
  AddFunction('function ParamStr(Index: Integer): string;');

{$IFNDEF PS_NOINTERFACES}
  with AddInterface(nil, IUnknown_Guid, 'IUnknown') do
  begin
    RegisterDummyMethod; // Query Interface
    RegisterDummyMethod; // _AddRef
    RegisterDummyMethod; // _Release
  end;
  with AddInterface(nil, IUnknown_Guid, 'IInterface') do
  begin
    RegisterDummyMethod; // Query Interface
    RegisterDummyMethod; // _AddRef
    RegisterDummyMethod; // _Release
  end;

 {$IFNDEF PS_NOIDISPATCH}
  with AddInterface(FindInterface('IUnknown'), IDispatch_Guid, 'IDispatch') do
  begin
    RegisterDummyMethod; // GetTypeCount
    RegisterDummyMethod; // GetTypeInfo
    RegisterDummyMethod; // GetIdsOfName
    RegisterDummyMethod; // Invoke
  end;
  with TPSInterfaceType(FindType('IDispatch')) do
  begin
    ExportName := True;
  end;
  AddDelphiFunction('function IdispatchInvoke(Self: IDispatch; PropertySet: Boolean; const Name: String; Par: array of Variant): Variant;');
 {$ENDIF}
{$ENDIF}

  AddDelphiFunction('function GetFileSize(FileName: string): Int64;');
end;

function TPSPascalCompiler.GetTypeCount: Longint;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  Result := FTypes.Count;
end;

function TPSPascalCompiler.GetType(I: Longint): TPSType;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  Result := FTypes[I];
end;

function TPSPascalCompiler.GetVarCount: Longint;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  Result := FVars.Count;
end;

function TPSPascalCompiler.GetVar(I: Longint): TPSVar;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  Result := FVars[i];
end;

function TPSPascalCompiler.GetProcCount: Longint;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  Result := FProcs.Count;
end;

function TPSPascalCompiler.GetProc(I: Longint): TPSProcedure;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  Result := FProcs[i];
end;




function TPSPascalCompiler.AddUsedFunction2(var Proc: TPSExternalProcedure): Cardinal;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  Proc := TPSExternalProcedure.Create;
  FProcs.Add(Proc);
  Result := FProcs.Count -1;
end;

function TPSPascalCompiler.AddVariable(const Name: tbtString; FType: TPSType): TPSVar;
var
  P: TPSVar;
  s:tbtString;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  if FType = nil then raise EPSCompilerException.CreateFmt(RPS_InvalidTypeForVar, [Name]);
  s := Fastuppercase(Name);
  if IsDuplicate(s,[dcVars]) then raise EPSCompilerException.CreateFmt(RPS_DuplicateIdent, [Name]);

  p := TPSVar.Create;
  p.OrgName := Name;
  p.Name := s;
  p.FType := AT2UT(FType);
  p.exportname := p.Name;
  if Assigned(FOnAddGlobalVar) then
    FOnAddGlobalVar(Self, p);
  FVars.Add(p);
  Result := P;
end;

function TPSPascalCompiler.AddAttributeType: TPSAttributeType;
begin
  if FAttributeTypes = nil then Raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  Result := TPSAttributeType.Create;
  FAttributeTypes.Add(Result);
end;

function TPSPascalCompiler.FindAttributeType(const Name: tbtString): TPSAttributeType;
var
  h, i: Integer;
  n: tbtString;
begin
  if FAttributeTypes = nil then Raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  n := FastUpperCase(Name);
  h := MakeHash(n);
  for i := FAttributeTypes.Count -1 downto 0 do
  begin
    result := TPSAttributeType(FAttributeTypes[i]);
    if (Result.NameHash = h) and (Result.Name = n) then
      exit;
  end;
  result := nil;
end;
function TPSPascalCompiler.GetConstCount: Longint;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  result := FConstants.Count;
end;

function TPSPascalCompiler.GetConst(I: Longint): TPSConstant;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  Result := TPSConstant(FConstants[i]);
end;

function TPSPascalCompiler.GetRegProcCount: Longint;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  Result := FRegProcs.Count;
end;

function TPSPascalCompiler.GetRegProc(I: Longint): TPSRegProc;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  Result := TPSRegProc(FRegProcs[i]);
end;


procedure TPSPascalCompiler.AddToFreeList(Obj: TObject);
begin
  FAutoFreeList.Add(Obj);
end;

function TPSPascalCompiler.AddConstantN(const Name,
  FType: tbtString): TPSConstant;
begin
  Result := AddConstant(Name, FindType(FType));
end;

//function TPSPascalCompiler.AddConstant(const Name: tbtString; const Value ): TPSConstant;
//begin
//  result := AddConstant( Name, FindType( 'Set' ) );
//  result.SetSet( Value );
//end;

function TPSPascalCompiler.AddConstant(const Name: tbtString; const Value: Integer): TPSConstant;
begin
  result := AddConstant( Name, FindType( 'Integer' ) ); // LONGINT
  result.SetInt( Value );
end;

{$IF CompilerVersion > 23}
function TPSPascalCompiler.AddConstant(const Name: tbtString; const Value: Cardinal): TPSConstant;
begin
  result := AddConstant( Name, FindType( 'Cardinal' ) ); // LONGWORD
  result.SetUInt( Value );
end;
{$IFEND}

{$IFNDEF PS_NOINT64}
{$IF CompilerVersion > 23}
function TPSPascalCompiler.AddConstant(const Name: tbtString; const Value: Int64): TPSConstant;
begin
  result := AddConstant( Name, FindType( 'Int64' ) ); // INT64
  result.SetInt64( Value );
end;
{$IFEND}
{$ENDIF PS_NOINT64}

{$IFNDEF PS_NOUINT64}
function TPSPascalCompiler.AddConstant(const Name: tbtString; const Value: UInt64): TPSConstant;
begin
  result := AddConstant( Name, FindType( 'UInt64' ) ); // UINT64
  result.SetUInt64( Value );
end;
{$ENDIF PS_NOUINT64}

function TPSPascalCompiler.AddConstant(const Name: tbtString; const Value: tbtAnsiString): TPSConstant;
begin
  result := AddConstant( Name, FindType( 'AnsiString' ) ); // ANSISTRING
  result.SetString( Value );
end;

function TPSPascalCompiler.AddConstant(const Name: tbtString; const Value: AnsiChar): TPSConstant;
begin
  result := AddConstant( Name, FindType( 'AnsiChar' ) ); // ANSICHAR
  result.SetChar( TbtChar(Value) );
end;

{$IFNDEF PS_NOWIDESTRING}
function TPSPascalCompiler.AddConstant(const Name: tbtString; const Value: WideChar): TPSConstant;
begin
  result := AddConstant( Name, FindType( 'WideChar' ) ); // WIDECHAR
  result.SetWideChar( Value );
end;

function TPSPascalCompiler.AddConstant(const Name: tbtString; const Value: tbtwidestring): TPSConstant;
begin
  result := AddConstant( Name, FindType( 'WideString' ) ); // WIDESTRING
  result.SetWideString( Value );
end;

{$IF CompilerVersion >= 23}
function TPSPascalCompiler.AddConstant(const Name: tbtString; const Value: tbtunicodestring): TPSConstant;
begin
  result := AddConstant( Name, FindType( 'UnicodeString' ) ); // UNICODESTRING
  result.SetUnicodeString( Value );
end;
{$IFEND}
{$ENDIF PS_NOWIDESTRING}

function TPSPascalCompiler.AddConstant(const Name: tbtString; const Value: Double): TPSConstant;
begin
  result := AddConstant( Name, FindType( 'Double' ) ); // DOUBLE
  result.SetExtended( Value );
end;

{$IF not defined(FPC) or defined(FPC_HAS_TYPE_EXTENDED)}
function TPSPascalCompiler.AddConstant(const Name: tbtString; const Value: Extended): TPSConstant;
begin
  result := AddConstant( Name, FindType( 'Extended' ) ); // EXTENDED
  result.SetExtended( Value );
end;
{$IFEND}

{$IF CompilerVersion > 23}
function TPSPascalCompiler.AddConstant(const Name: tbtString; const Value: TDateTime): TPSConstant;
begin
  result := AddConstant( Name, FindType( 'Double' ) ); // DOUBLE
  result.SetExtended( Value );
end;
{$IFEND}

function TPSPascalCompiler.AddTypeCopy(const Name: tbtString;
  TypeNo: TPSType): TPSType;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  TypeNo := GetTypeCopyLink(TypeNo);
  if Typeno = nil then raise EPSCompilerException.Create(RPS_InvalidType);
  Result := AddType(Name, BtTypeCopy);
  TPSTypeLink(Result).LinkTypeNo := TypeNo;
end;

function TPSPascalCompiler.AddTypeCopyN(const Name,
  FType: tbtString): TPSType;
begin
  Result := AddTypeCopy(Name, FindType(FType));
end;


function TPSPascalCompiler.AddUsedVariable(const Name: tbtString;
  FType: TPSType): TPSVar;
begin
  Result := AddVariable(Name, FType);
  if Result <> nil then
    Result.Use;
end;

function TPSPascalCompiler.AddUsedVariableN(const Name,
  FType: tbtString): TPSVar;
begin
  Result := AddVariable(Name, FindType(FType));
  if Result <> nil then
    Result.Use;
end;

function TPSPascalCompiler.AddVariableN(const Name,
  FType: tbtString): TPSVar;
begin
  Result := AddVariable(Name, FindType(FType));
end;

function TPSPascalCompiler.AddUsedPtrVariable(const Name: tbtString; FType: TPSType): TPSVar;
begin
  Result := AddVariable(Name, FType);
  if Result <> nil then
  begin
    result.SaveAsPointer := True;
    Result.Use;
  end;
end;

function TPSPascalCompiler.AddUsedPtrVariableN(const Name, FType: tbtString): TPSVar;
begin
  Result := AddVariable(Name, FindType(FType));
  if Result <> nil then
  begin
    result.SaveAsPointer := True;
    Result.Use;
  end;
end;

function TPSPascalCompiler.AddTypeS(const Name, Decl: tbtString): TPSType;
var
  Parser: TPSPascalParser;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  if not(AllowDuplicateRegister) and (FindType(Name)<>nil) then
      Raise EPSCompilerException.CreateFmt(RPS_DuplicateIdent, [Name]);

  Parser := TPSPascalParser.Create;
  try
    Parser.SetText(Decl);
    Result := ReadType(Name, Parser);
    if Result<>nil then
    begin
      Result.ExportName := True;
      Result.DeclarePos:=InvalidVal;
      {$IFDEF PS_USESSUPPORT}
      Result.DeclareUnit:=fModule;
      {$ENDIF}
      Result.DeclareRow:=0;
      Result.DeclareCol:=0;
    end;
  finally
    Parser.Free;
  end;
  if result = nil then Raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterType, [name]);
end;


function TPSPascalCompiler.CheckCompatProc(P: TPSType; ProcNo: Cardinal): Boolean;
var
  i: Longint;
  s1, s2: TPSParametersDecl;
begin
  if p.BaseType <> btProcPtr then begin
    Result := False;
    Exit;
  end;

  if p = FAnyMethod then begin
    Result := True;
    Exit;
  end;

  S1 := TPSProceduralType(p).ProcDef;

  if TPSProcedure(FProcs[ProcNo]).ClassType = TPSInternalProcedure then
    s2 := TPSInternalProcedure(FProcs[ProcNo]).Decl
  else
    s2 := TPSExternalProcedure(FProcs[ProcNo]).RegProc.Decl;
  if not IsSameScriptType(s1.Result, s2.Result) or (s1.ParamCount <> s2.ParamCount) then
  begin
    Result := False;
    Exit;
  end;
  for i := 0 to s1.ParamCount -1 do
  begin
    if (s1.Params[i].Mode <> s2.Params[i].Mode) or not IsSameScriptType(s1.Params[i].aType, s2.Params[i].aType) then
    begin
      Result := False;
      Exit;
    end;
  end;
  Result := True;
end;

function TPSPascalCompiler.MakeExportDecl(decl: TPSParametersDecl): tbtString;
var
  i: Longint;
begin
  if Decl.Result = nil then result := '-1' else
  result := IntToStr(Decl.Result.FinalTypeNo);

  { @ by value, ! var or out, # const (bytecode build 24): a native caller
    passes some const ones by reference }
  for i := 0 to decl.ParamCount -1 do
  begin
    if decl.GetParam(i).Mode <> pmIn then
      Result := Result + ' !'
    else if decl.GetParam(i).IsConst then
      Result := Result + ' #'
    else
      Result := Result + ' @';
    Result := Result + inttostr(decl.GetParam(i).aType.FinalTypeNo);
  end;
end;


function TPSPascalCompiler.IsIntBoolType(aType: TPSType): Boolean;
begin
  if Isboolean(aType) then begin Result := True; exit;end;

  case aType.BaseType of
    btU8, btS8, btU16, btS16, btU32, btS32{$IFNDEF PS_NOINT64}, btS64{$ENDIF}{$IFNDEF PS_NOUINT64}, btU64{$ENDIF}: Result := True;
  else
    Result := False;
  end;
end;


procedure TPSPascalCompiler.ParserError(Parser: TObject;
  Kind: TPSParserErrorKind);
begin
  FParserHadError := True;
  case Kind of
    ICOMMENTERROR: MakeError('', ecCommentError, '');
    ISTRINGERROR: MakeError('', ecStringError, '');
    ICHARERROR: MakeError('', ecCharError, '');
  else
    MakeError('', ecSyntaxError, '');
  end;
end;


function TPSPascalCompiler.AddDelphiFunction(const Decl: tbtString): TPSRegProc;
var
  p: TPSRegProc;
  pDecl: TPSParametersDecl;
  DOrgName: tbtString;
  FT: TPMFuncType;
  i, lOverloads: Longint;
  lName, lImport: tbtString;
  lType, lSelfType: TPSType;
begin
  if FProcs = nil then
    raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  pDecl := TPSParametersDecl.Create;
{$IFNDEF DELPHI25UP} // DELPHI_TOKYO_UP
  p := nil;
{$ENDIF}
  try
    if not ParseMethod(Self, '', Decl, DOrgName, pDecl, FT) then
      Raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterFunction, [Decl]);

    { a member of a type, function TRect.Width or class function TPath.Combine, is found through the type it
      names, an alias through its original (Integer's is LongInt's); the run time binds it by the name written }
    lName := FastUppercase(DOrgName);
    lImport := lName;
    lSelfType := nil;
    i := Pos(tbtChar('.'), lName);
    if i > 0 then
    begin
      lType := FindType(Copy(lName, 1, i - 1));
      if lType <> nil then
      begin
        lType := GetTypeCopyLink(lType);
        lName := lType.Name + Copy(lName, i, MaxInt);
      end;
      { one that is not static takes the value as Self }
      if FT <> mftStatic then
      begin
        if lType = nil then
          Raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterFunction, [Decl]);
        lSelfType := lType;
      end;
    end;

    if not(FAllowDuplicateRegister) AND not pDecl.Overload AND _IsRegisteredName(Self, lName) then
      Raise EPSCompilerException.CreateFmt(RPS_DuplicateIdent, [Decl]);

    p := TPSRegProc.Create;
    P.Name := lName;
    p.OrgName := DOrgName;
    p.ExportName := True;
    p.SelfType := lSelfType;
    if lImport <> lName then
      p.ImportName := lImport;
    i := Pos(tbtChar('.'), lName);
    if (i > 0) and (Pos('|' + Copy(lName, i + 1, MaxInt) + '|', FMemberNames) = 0) then
    begin
      if FMemberNames = '' then
        FMemberNames := '|';
      FMemberNames := FMemberNames + Copy(lName, i + 1, MaxInt) + '|';
    end;
    {$IFDEF PS_USESSUPPORT}
    p.DeclareUnit := fModule;
    {$ENDIF}
    p.Decl.Assign(pDecl);
    { an overload after the first is bound by a name of its own }
    if pDecl.Overload then
    begin
      lOverloads := 0;
      for i := 0 to FRegProcs.Count - 1 do
        if (TPSRegProc(FRegProcs[i]).NameHash = p.NameHash) and (TPSRegProc(FRegProcs[i]).Name = p.Name) and
          TPSRegProc(FRegProcs[i]).Decl.Overload then
          Inc(lOverloads);
      if lOverloads > 0 then
        p.ImportName := lImport + '$' + IntToStr(lOverloads + 1);
    end;

    FRegProcs.Add(p);

    if pDecl.Result = nil then
    begin
      p.ImportDecl := p.ImportDecl + #0;
    end else
      p.ImportDecl := p.ImportDecl + #1;
    if lSelfType <> nil then
      p.ImportDecl := p.ImportDecl + #1;
    for i := 0 to pDecl.ParamCount -1 do
    begin
      p.ImportDecl := p.ImportDecl + ParamModeBit(pDecl.Params[i]);
    end;

    if Assigned( FOnAddFunction ) then
      FOnAddFunction( Decl );
  finally
    pDecl.Free;
  end;
  Result := p;
end;

procedure TPSPascalCompiler.AddMemberProperty(const TypeName, PropertyName, PropertyType: tbtString;
  PropAC: TPSPropType; aStatic: Boolean);
var
  lSetter: TPSRegProc;
  lImport, lClass, lStatic: tbtString;
begin
  lClass := '';
  lStatic := '';
  if aStatic then
  begin
    lClass := 'class ';
    lStatic := '; static';
  end;
  { the setter first, renamed then, so that the getter's name is free }
  if PropAC <> iptR then
  begin
    lSetter := AddDelphiFunction(lClass + 'procedure ' + TypeName + '.' + PropertyName + '(const Value: ' + PropertyType +
      ')' + lStatic);
    lImport := lSetter.ImportName;
    lSetter.Name := lSetter.Name + '@';
    lSetter.OrgName := lSetter.OrgName + '@';
    lSetter.ImportName := lImport + '@';
  end;
  if PropAC <> iptW then
    AddDelphiFunction(lClass + 'function ' + TypeName + '.' + PropertyName + ': ' + PropertyType + lStatic);
end;

procedure TPSPascalCompiler.AddClassProperty(const TypeName, PropertyName, PropertyType: tbtString; PropAC: TPSPropType);
begin
  AddMemberProperty(TypeName, PropertyName, PropertyType, PropAC, True);
end;

procedure TPSPascalCompiler.AddTypeProperty(const TypeName, PropertyName, PropertyType: tbtString; PropAC: TPSPropType);
begin
  AddMemberProperty(TypeName, PropertyName, PropertyType, PropAC, False);
end;

{$IFNDEF PS_NOINTERFACES}
function TPSPascalCompiler.AddInterface(InheritedFrom: TPSInterface; Guid: TGuid; const Name: tbtString): TPSInterface;
var
  f: TPSType;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  f := FindType(Name);
  if (f<>nil) and not(FAllowDuplicateRegister) then
    Raise EPSCompilerException.CreateFmt(RPS_DuplicateIdent, [Name]);

  if (f <> nil) and (f is TPSInterfaceType) then
  begin
    result := TPSInterfaceType(f).Intf;
    Result.Guid := Guid;
    Result.InheritedFrom := InheritedFrom;
    exit;
  end;
  f := AddType(Name, btInterface);
  Result := TPSInterface.Create(Self, InheritedFrom, GUID, {FastUpperCase(Name)}f.Name, f);
  FInterfaces.Add(Result);
  TPSInterfaceType(f).Intf := Result;
end;

function TPSPascalCompiler.FindInterface(const Name: tbtString): TPSInterface;
var
  n: tbtString;
  i, nh: Longint;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  n := FastUpperCase(Name);
  nh := MakeHash(n);
  for i := FInterfaces.Count -1 downto 0 do
  begin
    Result := FInterfaces[i];
    if (Result.NameHash = nh) and (Result.Name = N) then
      exit;
  end;
  raise EPSCompilerException.CreateFmt(RPS_UnknownInterface, [Name]);
end;
{$ENDIF}
function TPSPascalCompiler.AddClass(InheritsFrom: TPSCompileTimeClass; aClass: TClass): TPSCompileTimeClass;
var
  f: TPSType;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  Result := FindClass(tbtstring(aClass.ClassName));
  if (Result<>nil) and ((Result.FInheritsFrom<>nil) or (Result.FClass<>nil)) and not(FAllowDuplicateRegister) then
    Raise EPSCompilerException.CreateFmt(RPS_DuplicateIdent, [aClass.ClassName]);
  if Result <> nil then
  begin
    if InheritsFrom <> nil then
      Result.FInheritsFrom := InheritsFrom;
    if Result.FClass = nil then
      Result.FClass := aClass;
    exit;
  end;
  f := AddType(tbtstring(aClass.ClassName), btClass);
  Result := TPSCompileTimeClass.CreateC(aClass, Self, f);
  Result.FInheritsFrom := InheritsFrom;
  FClasses.Add(Result);
  TPSClassType(f).Cl := Result;
  f.ExportName := True;
end;

function TPSPascalCompiler.AddClassN(InheritsFrom: TPSCompileTimeClass; const aClass: tbtString): TPSCompileTimeClass;
var
  f: TPSType;
begin
  if FProcs = nil then raise EPSCompilerException.Create(RPS_OnUseEventOnly);
  Result := FindClass(aClass);
  if (Result<>nil) and ((Result.FInheritsFrom<>nil) or (Result.FClass<>nil)) and not(FAllowDuplicateRegister) then
    Raise EPSCompilerException.CreateFmt(RPS_DuplicateIdent, [aClass]);
  if Result <> nil then
  begin
    if InheritsFrom <> nil then
      Result.FInheritsFrom := InheritsFrom;
    exit;
  end;
  f := AddType(aClass, btClass);
  Result := TPSCompileTimeClass.Create({FastUpperCase(aClass)}f.Name, Self, f);
  TPSClassType(f).Cl := Result;
  Result.FInheritsFrom := InheritsFrom;
  FClasses.Add(Result);
  f.ExportName := True;
end;

function TPSPascalCompiler.FindClass(const aClass: tbtString): TPSCompileTimeClass;
var
  i: Longint;
  Cl: tbtString;
  H: Longint;
  x: TPSCompileTimeClass;
begin
  cl := FastUpperCase(aClass);
  H := MakeHash(Cl);
  for i :=0 to FClasses.Count -1 do
  begin
    x := FClasses[I];
    if (X.FClassNameHash = H) and (X.FClassName = Cl) then
    begin
      Result := X;
      Exit;
    end;
  end;
  Result := nil;
end;

{
function TransDoubleToStr(D: Double): tbtString;
begin
  SetLength(Result, SizeOf(Double));
  Double((@Result[1])^) := D;
end;

function TransSingleToStr(D: Single): tbtString;
begin
  SetLength(Result, SizeOf(Single));
  Single((@Result[1])^) := D;
end;

function TransExtendedToStr(D: Extended): tbtString;
begin
  SetLength(Result, SizeOf(Extended));
  Extended((@Result[1])^) := D;
end;

function TransLongintToStr(D: Longint): tbtString;
begin
  SetLength(Result, SizeOf(Longint));
  Longint((@Result[1])^) := D;
end;

function TransCardinalToStr(D: Cardinal): tbtString;
begin
  SetLength(Result, SizeOf(Cardinal));
  Cardinal((@Result[1])^) := D;
end;

function TransWordToStr(D: Word): tbtString;
begin
  SetLength(Result, SizeOf(Word));
  Word((@Result[1])^) := D;
end;

function TransSmallIntToStr(D: SmallInt): tbtString;
begin
  SetLength(Result, SizeOf(SmallInt));
  SmallInt((@Result[1])^) := D;
end;

function TransByteToStr(D: Byte): tbtString;
begin
  SetLength(Result, SizeOf(Byte));
  Byte((@Result[1])^) := D;
end;

function TransShortIntToStr(D: ShortInt): tbtString;
begin
  SetLength(Result, SizeOf(ShortInt));
  ShortInt((@Result[1])^) := D;
end;
}
function TPSPascalCompiler.GetConstant(const Name: tbtString): TPSConstant;
var
  h, i: Longint;
  n: tbtString;
begin
  n := FastUppercase(name);
  h := MakeHash(n);
  for i := 0 to FConstants.Count -1 do
  begin
    result := TPSConstant(FConstants[i]);
    if (Result.NameHash = h) and (Result.Name = n) then exit;
  end;
  result := nil;
end;

function TPSPascalCompiler.GetVariable(const Name: tbtString): TPSVar;
var
  h, i: Longint;
  n: tbtString;

begin
  n := FastUppercase(name);
  h := MakeHash(n);

  for i := 0 to FVars.Count -1 do
  begin
    result := TPSVar(FVars[i]);
    if (Result.NameHash = h) and (Result.Name = n) then exit;
  end;
  result := nil;
end;

{$IFDEF PS_USESSUPPORT}
function TPSPascalCompiler.IsInLocalUnitList(s: tbtstring): Boolean;
begin
  s:=FastUpperCase(s);
  if (s = '') or (s=FastUpperCase(fModule)) or (s='SYSTEM') then
    Result := True
  else 
    Result := fUnit.HasUses(s);
end;
{$ENDIF}

{ TPSType }

constructor TPSType.Create;
begin
  inherited Create;
  FAttributes := TPSAttributes.Create;
  FFinalTypeNo := InvalidVal;
end;

destructor TPSType.Destroy;
begin
  FAttributes.Free;
  inherited;
end;

procedure TPSType.SetName(const Value: tbtString);
begin
  FName := Value;
  FNameHash := MakeHash(Value);
end;

procedure TPSType.Use;
begin
  FUsed := True;
end;

{ TPSRecordType }

function TPSRecordType.AddRecVal: PIFPSRecordFieldTypeDef;
begin
  Result := TPSRecordFieldTypeDef.Create;
  FRecordSubVals.Add(Result);
end;

constructor TPSRecordType.Create;
begin
  inherited Create;
  FRecordSubVals := TPSList.Create;
end;

destructor TPSRecordType.Destroy;
var
  i: Longint;
begin
  for i := FRecordSubVals.Count -1 downto 0 do
    TPSRecordFieldTypeDef(FRecordSubVals[I]).Free;
  FRecordSubVals.Free;
  inherited;
end;

function TPSRecordType.RecVal(I: Longint): PIFPSRecordFieldTypeDef;
begin
  Result := FRecordSubVals[I]
end;

function TPSRecordType.RecValCount: Longint;
begin
  Result := FRecordSubVals.Count;
end;


{ TPSRegProc }

constructor TPSRegProc.Create;
begin
  inherited Create;
  FDecl := TPSParametersDecl.Create;
end;

destructor TPSRegProc.Destroy;
begin
  FDecl.Free;
  inherited;
end;

procedure TPSRegProc.SetName(const Value: tbtString);
begin
  FName := Value;
  FNameHash := MakeHash(FName);
end;

function TPSRegProc.GetImportName: tbtString;
begin
  if FImportName <> '' then
    Result := FImportName
  else
    Result := FName;
end;

procedure TPSRegProc.SetImportName(const Value: tbtString);
begin
  FImportName := FastUppercase(Value);
end;

{ TPSRecordFieldTypeDef }

procedure TPSRecordFieldTypeDef.SetFieldOrgName(const Value: tbtString);
begin
  FFieldOrgName := Value;
  FFieldName := FastUppercase(Value);
  FFieldNameHash := MakeHash(FFieldName);
end;

{ TPSProcVar }

procedure TPSProcVar.SetName(const Value: tbtString);
begin
  FName := Value;
  FNameHash := MakeHash(FName);
end;

procedure TPSProcVar.Use;
begin
  FUsed := True;
end;



{ TPSInternalProcedure }

constructor TPSInternalProcedure.Create;
begin
  inherited Create;
  FProcVars := TPSList.Create;
  FLabels := TIfStringList.Create;
  FGotos := TIfStringList.Create;
  FDecl := TPSParametersDecl.Create;
end;

destructor TPSInternalProcedure.Destroy;
var
  i: Longint;
begin
  FDecl.Free;
  for i := FProcVars.Count -1 downto 0 do
    TPSProcVar(FProcVars[I]).Free;
  FProcVars.Free;
  FGotos.Free;
  FLabels.Free;
  inherited;
end;

procedure TPSInternalProcedure.ResultUse;
begin
  FResultUsed := True;
end;

procedure TPSInternalProcedure.SetName(const Value: tbtString);
begin
  FName := Value;
  FNameHash := MakeHash(FName);
end;

procedure TPSInternalProcedure.Use;
begin
  FUsed := True;
end;

function TPSEnumType.HighOrd: Longint;
begin
  Result := Longint(FHighValue);
end;

function TPSEnumType.OrdBaseType: TPSBaseType;
begin
  if FLowValue < 0 then
  begin
    if (FMinSize <= 1) and (FLowValue >= -128) and (HighOrd <= 127) then
      Result := btS8
    else if (FMinSize <= 2) and (FLowValue >= -32768) and (HighOrd <= 32767) then
      Result := btS16
    else
      Result := btS32;
  end else if (FMinSize <= 1) and (FHighValue <= 255) then
    Result := btU8
  else if (FMinSize <= 2) and (FHighValue <= 65535) then
    Result := btU16
  else
    Result := btU32;
end;

function TPSEnumType.OrdSize: Cardinal;
begin
  case OrdBaseType of
    btU8, btS8: Result := 1;
    btU16, btS16: Result := 2;
  else
    Result := 4;
  end;
end;

procedure TPSEnumType.SetHighValue(const aHighValue: Cardinal);
begin
  FHighValue := aHighValue;

  if FHighValue < 128 then
    FEnumSize := es8bit
  else if FHighValue < 32768 then
    FEnumSize := es16bit
  else
    FEnumSize := es32bit;
end;

{ TPSProcedure }
constructor TPSProcedure.Create;
begin
  inherited Create;
  FAttributes := TPSAttributes.Create;
end;

destructor TPSProcedure.Destroy;
begin
  FAttributes.Free;
  inherited;
end;

{ TPSVar }

procedure TPSVar.SetName(const Value: tbtString);
begin
  FName := Value;
  FNameHash := MakeHash(Value);
end;

procedure TPSVar.Use;
begin
  FUsed := True;
end;

{ TPSConstant }

destructor TPSConstant.Destroy;
begin
  DisposeVariant(FValue);
  inherited;
end;

procedure TPSConstant.SetChar(c: tbtChar);
begin
  if (FValue <> nil) then
  begin
    case FValue.FType.BaseType of
      btChar, btAnsiChar: FValue.tchar := c;
      btString: tbtString(FValue.tstring) := c;
      btAnsiString: TbtAnsiString(FValue.tstring) := TbtAnsiString(c);
      {$IFNDEF PS_NOWIDESTRING}
      btWideChar:FValue.tWideChar := TbtWideChar(c);
      btWideString: tbtwidestring(FValue.twidestring) := tbtWidestring(c);
      btUnicodeString: tbtUnicodestring(FValue.tunistring) := tbtUnicodestring(c);
      {$ENDIF}
    else
      raise EPSCompilerException.Create(RPS_ConstantValueMismatch);
    end;
  end else
    raise EPSCompilerException.Create(RPS_ConstantValueNotAssigned)
end;

procedure TPSConstant.SetExtended(const Val: Extended);
begin
  if (FValue <> nil) then
  begin
    case FValue.FType.BaseType of
      btSingle: FValue.tsingle := Val;
      btDouble: FValue.tdouble := Val;
      btExtended: FValue.textended := Val;
      btCurrency: FValue.tcurrency := Val;
    else
      raise EPSCompilerException.Create(RPS_ConstantValueMismatch);
    end;
  end else
    raise EPSCompilerException.Create(RPS_ConstantValueNotAssigned)
end;

procedure TPSConstant.SetInt(const Val: Longint);
begin
  if (FValue <> nil) then
  begin
    case FValue.FType.BaseType of
      btEnum: FValue.ts32 := Val;
      btU32, btS32: FValue.ts32 := Val;
      btU16, btS16: FValue.ts16 := Val;
      btU8, btS8: FValue.ts8 := Val;
      btSingle: FValue.tsingle := Val;
      btDouble: FValue.tdouble := Val;
      btExtended: FValue.textended := Val;
      btCurrency: FValue.tcurrency := Val;
      {$IFNDEF PS_NOINT64}
      bts64: FValue.ts64 := Val;
      {$ENDIF}
      {$IFNDEF PS_NOUINT64}
      {$IFNDEF FPC}
      {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
        {$IFOPT R+}
          {$DEFINE RANGECHECK_REENABLE}
          {$RANGECHECKS OFF} // {$R-}
        {$ENDIF}
      {$IFEND CompilerVersion <= 20} 
      {$ENDIF ~FPC}
      btu64: FValue.tu64 := Val;
      {$IFNDEF FPC}
      {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
        {$IFDEF RANGECHECK_REENABLE}
          {$RANGECHECKS ON} // {$R+}
          {$UNDEF RANGECHECK_REENABLE}
        {$ENDIF}
      {$IFEND CompilerVersion <= 20} 
      {$ENDIF ~FPC}
      {$ENDIF}
    else
      raise EPSCompilerException.Create(RPS_ConstantValueMismatch);
    end;
  end else
    raise EPSCompilerException.Create(RPS_ConstantValueNotAssigned)
end;

{$IFNDEF PS_NOINT64}
procedure TPSConstant.SetInt64(const Val: Int64);
begin
  if (FValue <> nil) then
  begin
    case FValue.FType.BaseType of
      btEnum: FValue.tu32 := Val;
      btU32, btS32: FValue.ts32 := Val;
      btU16, btS16: FValue.ts16 := Val;
      btU8, btS8: FValue.ts8 := Val;
      btSingle: FValue.tsingle := Val;
      btDouble: FValue.tdouble := Val;
      btExtended: FValue.textended := Val;
      btCurrency: FValue.tcurrency := Val;
      bts64: FValue.ts64 := Val;
      {$IFNDEF FPC}
      {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
        {$IFOPT R+}
          {$DEFINE RANGECHECK_REENABLE}
          {$RANGECHECKS OFF} // {$R-}
        {$ENDIF}
      {$IFEND CompilerVersion <= 20} 
      {$ENDIF ~FPC}
      btu64: FValue.tu64 := Val;
      {$IFNDEF FPC}
      {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
        {$IFDEF RANGECHECK_REENABLE}
          {$RANGECHECKS ON} // {$R+}
          {$UNDEF RANGECHECK_REENABLE}
        {$ENDIF}
      {$IFEND CompilerVersion <= 20} 
      {$ENDIF ~FPC}
    else
      raise EPSCompilerException.Create(RPS_ConstantValueMismatch);
    end;
  end else
    raise EPSCompilerException.Create(RPS_ConstantValueNotAssigned)
end;
{$ENDIF}

{$IFNDEF PS_NOUINT64}
procedure TPSConstant.SetUInt64(const Val: UInt64);
begin
  if (FValue <> nil) then
  begin
    case FValue.FType.BaseType of
      btEnum: FValue.tu32 := Val;
      btU32, btS32: FValue.ts32 := Val;
      btU16, btS16: FValue.ts16 := Val;
      btU8, btS8: FValue.ts8 := Val;
      btSingle: FValue.tsingle := Val;
      btDouble: FValue.tdouble := Val;
      btExtended: FValue.textended := Val;
      btCurrency: FValue.tcurrency := Val;
      bts64: FValue.ts64 := Val;
      {$IFNDEF FPC}
      {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
        {$IFOPT R+}
          {$DEFINE RANGECHECK_REENABLE}
          {$RANGECHECKS OFF} // {$R-}
        {$ENDIF}
      {$IFEND CompilerVersion <= 20} 
      {$ENDIF ~FPC}
      btu64: FValue.tu64 := Val;
      {$IFNDEF FPC}
      {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
        {$IFDEF RANGECHECK_REENABLE}
          {$RANGECHECKS ON} // {$R+}
          {$UNDEF RANGECHECK_REENABLE}
        {$ENDIF}
      {$IFEND CompilerVersion <= 20} 
      {$ENDIF ~FPC}
    else
      raise EPSCompilerException.Create(RPS_ConstantValueMismatch);
    end;
  end else
    raise EPSCompilerException.Create(RPS_ConstantValueNotAssigned)
end;
{$ENDIF}

procedure TPSConstant.SetName(const Value: tbtString);
begin
  FName := Value;
  FNameHash := MakeHash(Value);
end;


procedure TPSConstant.SetSet(const val);
begin
  if (FValue <> nil) then
  begin
    case FValue.FType.BaseType of
      btSet:
        begin
          if length(tbtstring(FValue.tstring)) <> TPSSetType(FValue.FType).ByteSize then
            SetLength(tbtstring(FValue.tstring), TPSSetType(FValue.FType).ByteSize);
          UniqueString(tbtstring(FValue.tstring));
          Move(Val, FValue.tstring^, TPSSetType(FValue.FType).ByteSize);
        end;
    else
      raise EPSCompilerException.Create(RPS_ConstantValueMismatch);
    end;
  end else
    raise EPSCompilerException.Create(RPS_ConstantValueNotAssigned)
end;

procedure TPSConstant.SetString(const Val: tbtString);
begin
  if (FValue <> nil) then
  begin
    case FValue.FType.BaseType of
      btChar, btAnsiChar: FValue.tchar := (Val+#0)[1];
      btString: tbtString(FValue.tstring) := val;
      btAnsiString: TbtAnsiString(FValue.tstring) := TbtAnsiString(val);
      {$IFNDEF PS_NOWIDESTRING}
      btWideChar: begin
        if Length(Val) > 0 then
          FValue.tWideChar := WideChar(Val[1])
        else
          FValue.tWideChar := WideChar((#0));
      end;
      btWideString: tbtwidestring(FValue.twidestring) := tbtwidestring(val);
      btUnicodeString: tbtunicodestring(FValue.tunistring) := tbtunicodestring(val);
      {$ENDIF}
    else
      raise EPSCompilerException.Create(RPS_ConstantValueMismatch);
    end;
  end else
    raise EPSCompilerException.Create(RPS_ConstantValueNotAssigned)
end;

procedure TPSConstant.SetUInt(const Val: Cardinal);
begin
  if (FValue <> nil) then
  begin
    case FValue.FType.BaseType of
      btEnum: FValue.tu32 := Val;
      btU32, btS32: FValue.tu32 := Val;
      btU16, btS16: FValue.tu16 := Val;
      btU8, btS8: FValue.tu8 := Val;
      btSingle: FValue.tsingle := Val;
      btDouble: FValue.tdouble := Val;
      btExtended: FValue.textended := Val;
      btCurrency: FValue.tcurrency := Val;
      {$IFNDEF PS_NOINT64}
      bts64: FValue.ts64 := Val;
      {$ENDIF}
      {$IFNDEF PS_NOINT64}
      {$IFNDEF FPC}
      {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
        {$IFOPT R+}
          {$DEFINE RANGECHECK_REENABLE}
          {$RANGECHECKS OFF} // {$R-}
        {$ENDIF}
      {$IFEND CompilerVersion <= 20} 
      {$ENDIF ~FPC}
      btu64: FValue.tu64 := Val;
      {$IFNDEF FPC}
      {$IF CompilerVersion <= 20} // RangeCheck might cause Internal-Error C1118
        {$IFDEF RANGECHECK_REENABLE}
          {$RANGECHECKS ON} // {$R+}
          {$UNDEF RANGECHECK_REENABLE}
        {$ENDIF}
      {$IFEND CompilerVersion <= 20} 
      {$ENDIF ~FPC}
      {$ENDIF}
    else
      raise EPSCompilerException.Create(RPS_ConstantValueMismatch);
    end;
  end else
    raise EPSCompilerException.Create(RPS_ConstantValueNotAssigned)
end;

{$IFNDEF PS_NOWIDESTRING}
procedure TPSConstant.SetWideChar(const val: WideChar);
begin
  if (FValue <> nil) then
  begin
    case FValue.FType.BaseType of
      btString: tbtString(FValue.tstring) := tbtstring(val);
      btAnsiString: TbtAnsiString(FValue.tstring) := TbtAnsiString(val);
      btWideChar: FValue.twidechar := val;
      btWideString: tbtwidestring(FValue.twidestring) := val;
      btUnicodeString: tbtUnicodestring(FValue.tUniString) := val;
    else
      raise EPSCompilerException.Create(RPS_ConstantValueMismatch);
    end;
  end else
    raise EPSCompilerException.Create(RPS_ConstantValueNotAssigned)
end;

procedure TPSConstant.SetWideString(const val: tbtwidestring);
begin
  if (FValue <> nil) then
  begin
    case FValue.FType.BaseType of
      btString: tbtString(FValue.tstring) := tbtstring(val);
      btAnsiString: TbtAnsiString(FValue.tstring) := TbtAnsiString(val);
      btWideString: tbtwidestring(FValue.twidestring) := val;
      btUnicodeString: tbtunicodestring(FValue.tunistring) := val;
    else
      raise EPSCompilerException.Create(RPS_ConstantValueMismatch);
    end;
  end else
    raise EPSCompilerException.Create(RPS_ConstantValueNotAssigned)
end;
procedure TPSConstant.SetUnicodeString(const val: tbtunicodestring);
begin
  if (FValue <> nil) then
  begin
    case FValue.FType.BaseType of
      btString: tbtString(FValue.tstring) := tbtstring(val);
      btAnsiString: TbtAnsiString(FValue.tstring) := TbtAnsiString(val);
      btWideString: tbtwidestring(FValue.twidestring) := val;
      btUnicodeString: tbtunicodestring(FValue.tunistring) := val;
    else
      raise EPSCompilerException.Create(RPS_ConstantValueMismatch);
    end;
  end else
    raise EPSCompilerException.Create(RPS_ConstantValueNotAssigned)
end;
{$ENDIF}
{ TPSPascalCompilerError }

function TPSPascalCompilerError.ErrorType: tbtString;
begin
  Result := tbtstring(RPS_Error);
end;

function TPSPascalCompilerError.ShortMessageToString: tbtString;
{$IFDEF FPC}
var
  lOrd: Integer;
{$ENDIF}
begin
  {$IFDEF FPC}
  { Free Pascal, optimising, jumps through an unbounded table for a case that
    names every value: a value past the enumeration is answered here, as the
    else below answers it on Delphi }
  lOrd := Ord(Error);
  if (lOrd < Ord(Low(TPSPascalCompilerErrorType))) or (lOrd > Ord(High(TPSPascalCompilerErrorType))) then begin
    Result := tbtString(RPS_UnknownError);
    Exit;
  end;
  {$ENDIF}
  case Error of
    ecUnknownIdentifier: Result := tbtstring(Format (RPS_UnknownIdentifier, [Param]));
    ecIdentifierExpected: Result := tbtstring(RPS_IdentifierExpected);
    ecCommentError: Result := tbtstring(RPS_CommentError);
    ecStringError: Result := tbtstring(RPS_StringError);
    ecCharError: Result := tbtstring(RPS_CharError);
    ecSyntaxError: Result := tbtstring(RPS_SyntaxError);
    ecUnexpectedEndOfFile: Result := tbtstring(RPS_EOF);
    ecSemicolonExpected: Result := tbtstring(RPS_SemiColonExpected);
    ecBeginExpected: Result := tbtstring(RPS_BeginExpected);
    ecPeriodExpected: Result := tbtstring(RPS_PeriodExpected);
    ecDuplicateIdentifier: Result := tbtstring(Format (RPS_DuplicateIdent, [Param]));
    ecColonExpected: Result := tbtstring(RPS_ColonExpected);
    ecUnknownType: Result := tbtstring(Format (RPS_UnknownType, [Param]));
    ecCloseRoundExpected: Result := tbtstring(RPS_CloseRoundExpected);
    ecTypeMismatch: Result := tbtstring(RPS_TypeMismatch);
    ecInternalError: Result := tbtstring(Format (RPS_InternalError, [Param]));
    ecAssignmentExpected: Result := tbtstring(RPS_AssignmentExpected);
    ecThenExpected: Result := tbtstring(RPS_ThenExpected);
    ecDoExpected: Result := tbtstring(RPS_DoExpected);
    ecNoResult: Result := tbtstring(RPS_NoResult);
    ecOpenRoundExpected: Result := tbtstring(RPS_OpenRoundExpected);
    ecCommaExpected: Result := tbtstring(RPS_CommaExpected);
    ecToExpected: Result := tbtstring(RPS_ToExpected);
    ecIsExpected: Result := tbtstring(RPS_IsExpected);
    ecOfExpected: Result := tbtstring(RPS_OfExpected);
    ecCloseBlockExpected: Result := tbtstring(RPS_CloseBlockExpected);
    ecVariableExpected: Result := tbtstring(RPS_VariableExpected);
    ecStringExpected: result := tbtstring(RPS_StringExpected);
    ecEndExpected: Result := tbtstring(RPS_EndExpected);
    ecUnSetLabel: Result := tbtstring(Format (RPS_UnSetLabel, [Param]));
    ecNotInLoop: Result := tbtstring(RPS_NotInLoop);
    ecInvalidJump: Result := tbtstring(RPS_InvalidJump);
    ecOpenBlockExpected: Result := tbtstring(RPS_OpenBlockExpected);
    ecWriteOnlyProperty: Result := tbtstring(RPS_WriteOnlyProperty);
    ecReadOnlyProperty: Result := tbtstring(RPS_ReadOnlyProperty);
    ecClassTypeExpected: Result := tbtstring(RPS_ClassTypeExpected);
    ecCustomError: Result := Param;
    ecDivideByZero: Result := tbtstring(RPS_DivideByZero);
    ecMathError: Result := tbtstring(RPS_MathError);
    ecUnsatisfiedForward: Result := tbtstring(Format (RPS_UnsatisfiedForward, [Param]));
    ecForwardParameterMismatch: Result := tbtstring(RPS_ForwardParameterMismatch);
    ecInvalidnumberOfParameters: Result := tbtstring(RPS_InvalidNumberOfParameter);
    {$IFDEF PS_USESSUPPORT}
    ecNotAllowed : Result:=tbtstring(Format(RPS_NotAllowed,[Param]));
    ecUnitNotFoundOrContainsErrors: Result:=tbtstring(Format(RPS_UnitNotFound,[Param]));
    ecCrossReference: Result:=tbtstring(Format(RPS_CrossReference,[Param]));
    {$ENDIF}
    ecUnClosedAttributes: Result:=tbtstring(RPS_UnClosedAttributes);
  else
    Result := tbtstring(RPS_UnknownError);
  end;
end;


{ TPSPascalCompilerHint }

function TPSPascalCompilerHint.ErrorType: tbtString;
begin
  Result := tbtstring(RPS_Hint);
end;

function TPSPascalCompilerHint.ShortMessageToString: tbtString;
{$IFDEF FPC}
var
  lOrd: Integer;
{$ENDIF}
begin
  {$IFDEF FPC}
  { Free Pascal, optimising, jumps through an unbounded table for a case that
    names every value: a value past the enumeration is answered here, as the
    else below answers it on Delphi }
  lOrd := Ord(Hint);
  if (lOrd < Ord(Low(TPSPascalCompilerHintType))) or (lOrd > Ord(High(TPSPascalCompilerHintType))) then begin
    Result := tbtString(RPS_UnknownHint);
    Exit;
  end;
  {$ENDIF}
  case Hint of
    ehVariableNotUsed: Result := tbtstring(Format (RPS_VariableNotUsed, [Param]));
    ehFunctionNotUsed: Result := tbtstring(Format (RPS_FunctionNotUsed, [Param]));
    ehCustomHint: Result := Param;
  else
    Result := tbtstring(RPS_UnknownHint);
  end;
end;

{ TPSPascalCompilerWarning }

function TPSPascalCompilerWarning.ErrorType: tbtString;
begin
  Result := tbtstring(RPS_Warning);
end;

function TPSPascalCompilerWarning.ShortMessageToString: tbtString;
{$IFDEF FPC}
var
  lOrd: Integer;
{$ENDIF}
begin
  {$IFDEF FPC}
  { Free Pascal, optimising, jumps through an unbounded table for a case that
    names every value: a value past the enumeration is answered here, as the
    else below answers it on Delphi }
  lOrd := Ord(Warning);
  if (lOrd < Ord(Low(TPSPascalCompilerWarningType))) or (lOrd > Ord(High(TPSPascalCompilerWarningType))) then begin
    Result := tbtString(RPS_UnknownWarning);
    Exit;
  end;
  {$ENDIF}
  case Warning of
    ewCustomWarning: Result := Param;
    ewCalculationAlwaysEvaluatesTo: Result := tbtstring(Format (RPS_CalculationAlwaysEvaluatesTo, [Param]));
    ewIsNotNeeded: Result := tbtstring(Format (RPS_IsNotNeeded, [Param]));
    ewAbstractClass: Result := tbtstring(RPS_AbstractClass);
  else
    Result := tbtstring(RPS_UnknownWarning);
  end;
end;

{ TPSPascalCompilerMessage }

function TPSPascalCompilerMessage.MessageToString: tbtString;
begin
  Result := '['+ErrorType+'] '+FModuleName+'('+IntToStr(FRow)+':'+IntToStr(FCol)+'): '+ShortMessageToString;
end;

procedure TPSPascalCompilerMessage.SetParserPos(Parser: TPSPascalParser);
begin
  FPosition := Parser.CurrTokenPos;
  FRow := Parser.Row;
  FCol := Parser.Col;
end;

procedure TPSPascalCompilerMessage.SetCustomPos(Pos, Row, Col: Cardinal);
begin
  FPosition := Pos;
  FRow := Row;
  FCol := Col;
end;

{ TUnConstOperation }

destructor TUnConstOperation.Destroy;
begin
  FVal1.Free;
  inherited;
end;


{ TBinConstOperation }

destructor TBinConstOperation.Destroy;
begin
  FVal1.Free;
  FVal2.Free;
  inherited;
end;

{ TConstData }

destructor TConstData.Destroy;
begin
  DisposeVariant(FData);
  inherited;
end;


{ TConstOperation }

procedure TConstOperation.SetPos(Parser: TPSPascalParser);
begin
  FDeclPosition := Parser.CurrTokenPos;
  FDeclRow := Parser.Row;
  FDeclCol := Parser.Col;
end;

{ TPSValue }

procedure TPSValue.SetParserPos(P: TPSPascalParser);
begin
  FPos := P.CurrTokenPos;
  FRow := P.Row;
  FCol := P.Col;
end;

{ TPSValueData }

destructor TPSValueData.Destroy;
begin
  DisposeVariant(FData);
  inherited;
end;


{ TPSValueReplace }

constructor TPSValueReplace.Create;
begin
  inherited;
  FFreeNewValue := True;
  FReplaceTimes := 1;
end;

destructor TPSValueReplace.Destroy;
begin
  if FFreeOldValue then
    FOldValue.Free;
  if FFreeNewValue then
    FNewValue.Free;
  FKeep.Free;
  inherited;
end;



{ TPSUnValueOp }

destructor TPSUnValueOp.Destroy;
begin
  FVal1.Free;
  inherited;
end;

{ TPSBinValueOp }

destructor TPSBinValueOp.Destroy;
begin
  FVal1.Free;
  FVal2.Free;
  inherited;
end;




{ TPSSubValue }

destructor TPSSubValue.Destroy;
begin
  FSubNo.Free;
  inherited;
end;

{ TPSValueVar }

constructor TPSValueVar.Create;
begin
  inherited Create;
  FRecItems := TPSList.Create;
end;

destructor TPSValueVar.Destroy;
var
  i: Longint;
begin
  for i := 0 to FRecItems.Count -1 do
    TPSSubItem(FRecItems[I]).Free;
  FRecItems.Free;
  inherited;
end;

function TPSValueVar.GetRecCount: Cardinal;
begin
  Result := FRecItems.Count;
end;

function TPSValueVar.GetRecItem(I: Cardinal): TPSSubItem;
begin
  Result := FRecItems[I];
end;

function TPSValueVar.RecAdd(Val: TPSSubItem): Cardinal;
begin
  Result := FRecItems.Add(Val);
end;

procedure TPSValueVar.RecDelete(I: Cardinal);
var
  rr :TPSSubItem;
begin
  rr := FRecItems[i];
  FRecItems.Delete(I);
  rr.Free;
end;

{ TPSValueProc }

destructor TPSValueProc.Destroy;
begin
  FSelfPtr.Free;
  FParameters.Free;
  inherited;
end;
{ TPSParameter }

destructor TPSParameter.Destroy;
begin
  FTempVar.Free;
  FValue.Free;
  inherited;
end;


  { TPSParameters }

function TPSParameters.Add: TPSParameter;
begin
  Result := TPSParameter.Create;
  FItems.Add(Result);
end;

constructor TPSParameters.Create;
begin
  inherited Create;
  FItems := TPSList.Create;
end;

procedure TPSParameters.Delete(I: Cardinal);
var
  p: TPSParameter;
begin
  p := FItems[I];
  FItems.Delete(i);
  p.Free;
end;

destructor TPSParameters.Destroy;
var
  i: Longint;
begin
  for i := FItems.Count -1 downto 0 do
    TPSParameter(FItems[I]).Free;
  FItems.Free;
  inherited;
end;

function TPSParameters.GetCount: Cardinal;
begin
  Result := FItems.Count;
end;

function TPSParameters.GetItem(I: Longint): TPSParameter;
begin
  Result := FItems[I];
end;


{ TPSValueArray }

function TPSValueArray.Add(Item: TPSValue): Cardinal;
begin
  Result := FItems.Add(Item);
end;

constructor TPSValueArray.Create;
begin
  inherited Create;
  FItems := TPSList.Create;
end;

procedure TPSValueArray.Delete(I: Cardinal);
begin
  FItems.Delete(i);
end;

destructor TPSValueArray.Destroy;
var
  i: Longint;
begin
  for i := FItems.Count -1 downto 0 do
    TPSValue(FItems[I]).Free;
  FItems.Free;

  inherited;
end;

function TPSValueArray.GetCount: Cardinal;
begin
  Result := FItems.Count;
end;

function TPSValueArray.GetItem(I: Cardinal): TPSValue;
begin
  Result := FItems[I];
end;


{ TPSValueAllocatedStackVar }

destructor TPSValueAllocatedStackVar.Destroy;
var
  pv: TPSProcVar;
begin
  {$IFDEF IDE_DEBUG}
  if Cardinal(LocalVarNo +1) <> proc.ProcVars.Count then
  begin
    Abort;
    exit;
  end;
  {$ENDIF IDE_DEBUG}
  if Proc <> nil then
  begin
    pv := Proc.ProcVars[Proc.ProcVars.Count -1];
    Proc.ProcVars.Delete(Proc.ProcVars.Count -1);
    pv.Free;
    {$IFDEF FPC}
    _PSAppendByteA(Proc.FData, CM_PO);
    {$ELSE}
    Proc.Data := Proc.Data + TbtAnsiChar(CM_PO);
    {$ENDIF}
  end;
  inherited;
end;




function AddImportedClassVariable(Sender: TPSPascalCompiler; const VarName, VarType: tbtString): Boolean;
var
  P: TPSVar;
begin
  P := Sender.AddVariableN(VarName, VarType);
  if p = nil then
  begin
    Result := False;
    Exit;
  end;
  SetVarExportName(P, FastUppercase(VarName));
  p.Use;
  Result := True;
end;


{'class:'+CLASSNAME+'|'+FUNCNAME+'|'+chr(CallingConv)+chr(hasresult)+params

For property write functions there is an '@' after the funcname.
}

const
  ProcHDR = 'procedure a;';



{ TPSCompileTimeClass }

function TPSCompileTimeClass.CastToType(IntoType: TPSType;
  var ProcNo: Cardinal): Boolean;
var
  P: TPSExternalProcedure;
begin
  if (IntoType <> nil) and (IntoType.BaseType <> btClass) and (IntoType.BaseType <> btInterface) then
  begin
    Result := False;
    exit;
  end;
  if FCastProc <> InvalidVal then
  begin
    Procno := FCastProc;
    Result := True;
    exit;
  end;
  ProcNo := FOwner. AddUsedFunction2(P);
  P.RegProc := FOwner.AddFunction(ProcHDR);
  P.RegProc.Name := '';

  with P.RegProc.Decl.AddParam do
  begin
    OrgName := 'Org';
    aType := Self.FType;
  end;
  with P.RegProc.Decl.AddParam do
  begin
    OrgName := 'TypeNo';
    aType := FOwner.at2ut(FOwner.FindBaseType(btU32));
  end;
  P.RegProc.Decl.Result := IntoType;
  P.RegProc.ImportDecl := 'class:+';
  FCastProc := ProcNo;
  Result := True;
end;


function TPSCompileTimeClass.ClassFunc_Call(Index: IPointer;
  var ProcNo: Cardinal): Boolean;
var
  C: TPSDelphiClassItemConstructor;
  P: TPSExternalProcedure;
  s: tbtString;
  i: Longint;

begin
  if FIsAbstract then
    FOwner.MakeWarning('', ewAbstractClass, '');
  C := Pointer(Index);
  if c.MethodNo = InvalidVal then
  begin
    ProcNo := FOwner.AddUsedFunction2(P);
    P.RegProc := FOwner.AddFunction(ProcHDR);
    P.RegProc.Name := '';
    P.RegProc.Decl.Assign(c.Decl);
    P.RegProc.MethodItem := C;
    s := 'class:' + C.Owner.FClassName + '|' + C.ImportName + '|'+ chr(0);
    if c.Decl.Result = nil then
      s := s + #0
    else
      s := s + #1;
    for i := 0 to C.Decl.ParamCount -1 do
    begin
      s := s + ParamModeBit(c.Decl.Params[i]);
    end;
    P.RegProc.ImportDecl := s;
    C.MethodNo := ProcNo;
  end else begin
     ProcNo := c.MethodNo;
  end;
  Result := True;
end;

function TPSCompileTimeClass.ClassFunc_Find(const Name: tbtString;
  var Index: IPointer): Boolean;
var
  H: Longint;
  I: Longint;
  CurrClass: TPSCompileTimeClass;
  C: TPSDelphiClassItem;
begin
  H := MakeHash(Name);
  CurrClass := Self;
  while CurrClass <> nil do
  begin
    for i := CurrClass.FClassItems.Count -1 downto 0 do
    begin
      C := CurrClass.FClassItems[I];
      if (c is TPSDelphiClassItemConstructor) and (C.NameHash = H) and (C.Name = Name) then
      begin
        Index := IPointer(C);
        Result := True;
        exit;
      end;
    end;
    CurrClass := CurrClass.FInheritsFrom;
  end;
  Result := False;
end;


class function TPSCompileTimeClass.CreateC(FClass: TClass; aOwner: TPSPascalCompiler; aType: TPSType): TPSCompileTimeClass;
begin
  Result := TPSCompileTimeClass.Create(FastUpperCase(tbtstring(FClass.ClassName)), aOwner, aType);
  Result.FClass := FClass;
end;

constructor TPSCompileTimeClass.Create(ClassName: tbtString; aOwner: TPSPascalCompiler; aType: TPSType);
begin
  inherited Create;
  FType := aType;
  FCastProc := InvalidVal;
  FNilProc := InvalidVal;

  FDefaultProperty := InvalidVal;
  FClassName := Classname;
  FClassNameHash := MakeHash(FClassName);
  FClassItems := TPSList.Create;
  FOwner := aOwner;
end;

destructor TPSCompileTimeClass.Destroy;
var
  I: Longint;
begin
  for i := FClassItems.Count -1 downto 0 do
    TPSDelphiClassItem(FClassItems[I]).Free;
  FClassItems.Free;
  inherited;
end;


function TPSCompileTimeClass.Func_Call(Index: TPSDelphiClassItem;
  var ProcNo: Cardinal): Boolean;
var
  C: TPSDelphiClassItemMethod;
  P: TPSExternalProcedure;
  i: Longint;
  s: tbtString;

begin
  C := Index as TPSDelphiClassItemMethod;
  if c.MethodNo = InvalidVal then
  begin
    ProcNo := FOwner.AddUsedFunction2(P);
    P.RegProc := FOwner.AddFunction(ProcHDR);
    P.RegProc.Name := '';
    p.RegProc.Decl.Assign(c.Decl);
    P.RegProc.MethodItem := C;
    s := 'class:' + C.Owner.FClassName + '|' + C.ImportName + '|'+ chr(0);
    if c.Decl.Result = nil then
      s := s + #0
    else
      s := s + #1;
    for i := 0 to c.Decl.ParamCount -1 do
    begin
      s := s + ParamModeBit(c.Decl.Params[i]);
    end;
    P.RegProc.ImportDecl := s;
    C.MethodNo := ProcNo;
  end else begin
     ProcNo := c.MethodNo;
  end;
  Result := True;
end;

function TPSCompileTimeClass.Func_Find(const Name: tbtString;
  var Index: TPSDelphiClassItem): Boolean;
var
  H: Longint;
  I: Longint;
  CurrClass: TPSCompileTimeClass;
  C: TPSDelphiClassItem;
begin
  H := MakeHash(Name);
  CurrClass := Self;
  while CurrClass <> nil do
  begin
    for i := CurrClass.FClassItems.Count -1 downto 0 do
    begin
      C := CurrClass.FClassItems[I];
      if (c is TPSDelphiClassItemMethod) and (C.NameHash = H) and (C.Name = Name) then
      begin
        Index := C;
        Result := True;
        exit;
      end;
    end;
    CurrClass := CurrClass.FInheritsFrom;
  end;
  Result := False;
end;

function TPSCompileTimeClass.GetCount: Longint;
begin
  Result := FClassItems.Count;
end;

function TPSCompileTimeClass.GetItem(i: Longint): TPSDelphiClassItem;
begin
  Result := FClassItems[i];
end;

function TPSCompileTimeClass.IsCompatibleWith(aType: TPSType): Boolean;
var
  Temp: TPSCompileTimeClass;
begin
  if (atype.BaseType <> btClass) then
  begin
    Result := False;
    exit;
  end;
  temp := TPSClassType(aType).Cl;
  while Temp <> nil do
  begin
    if Temp = Self then
    begin
      Result := True;
      exit;
    end;
    Temp := Temp.FInheritsFrom;
  end;
  Result := False;
end;

function TPSCompileTimeClass.Property_Find(const Name: tbtString;
  var Index: TPSDelphiClassItem): Boolean;
var
  H: Longint;
  I: Longint;
  CurrClass: TPSCompileTimeClass;
  C: TPSDelphiClassItem;
begin
  if Name = '' then
  begin
    CurrClass := Self;
    while CurrClass <> nil do
    begin
      if CurrClass.FDefaultProperty <> InvalidVal then
      begin
        Index := TPSDelphiClassItem(CurrClass.FClassItems[Currclass.FDefaultProperty]);
        result := True;
        exit;
      end;
      CurrClass := CurrClass.FInheritsFrom;
    end;
    Result := False;
    exit;
  end;
  H := MakeHash(Name);
  CurrClass := Self;
  while CurrClass <> nil do
  begin
    for i := CurrClass.FClassItems.Count -1 downto 0 do
    begin
      C := CurrClass.FClassItems[I];
      if (c is TPSDelphiClassItemProperty) and (C.NameHash = H) and (C.Name = Name) then
      begin
        Index := C;
        Result := True;
        exit;
      end;
    end;
    CurrClass := CurrClass.FInheritsFrom;
  end;
  Result := False;
end;

function TPSCompileTimeClass.Property_Get(Index: TPSDelphiClassItem;
  var ProcNo: Cardinal): Boolean;
var
  C: TPSDelphiClassItemProperty;
  P: TPSExternalProcedure;
  s: tbtString;

begin
  C := Index as TPSDelphiClassItemProperty;
  if c.AccessType = iptW then
  begin
    Result := False;
    exit;
  end;
  if c.ReadProcNo = InvalidVal then
  begin
    ProcNo := FOwner.AddUsedFunction2(P);
    P.RegProc := FOwner.AddFunction(ProcHDR);
    P.RegProc.Name := '';
    P.RegProc.Decl.Result := C.Decl.Result;
    s := 'class:' + C.Owner.FClassName + '|' + C.Name + '|'+#0#0#0#0;
    Longint((@(s[length(s)-3]))^) := c.Decl.ParamCount +1;
    P.RegProc.ImportDecl := s;
    C.ReadProcNo := ProcNo;
  end else begin
     ProcNo := c.ReadProcNo;
  end;
  Result := True;
end;

function TPSCompileTimeClass.Property_MakeHeader(Index: TPSDelphiClassItem): TPSParametersDecl;
var C: TPSDelphiClassItemProperty;
begin
  C := Index as TPSDelphiClassItemProperty;
  Result := TPSParametersDecl.Create;
  FOwner.UseProc(C.Decl);
  Result.Assign(C.Decl);
end;

function TPSCompileTimeClass.Property_Set(Index: TPSDelphiClassItem;
  var ProcNo: Cardinal): Boolean;
var
  C: TPSDelphiClassItemProperty;
  P: TPSExternalProcedure;
  s: tbtString;

begin
  C := Index as TPSDelphiClassItemProperty;
  Result := c.AccessType <> iptR;
  if not Result then
    Exit;
  if c.WriteProcNo = InvalidVal then
  begin
    ProcNo := FOwner.AddUsedFunction2(P);
    P.RegProc := FOwner.AddFunction(ProcHDR);
    P.RegProc.Name := '';
    s := 'class:' + C.Owner.FClassName + '|' + C.Name + '@|'#0#0#0#0;
    Longint((@(s[length(s)-3]))^) := C.Decl.ParamCount+1;
    P.RegProc.ImportDecl := s;
    C.WriteProcNo := ProcNo;
  end else begin
     ProcNo := c.WriteProcNo;
  end;
end;

function TPSCompileTimeClass.RegisterMethod(const Decl: tbtString; const ImportName: tbtString): Boolean;
var
  DOrgName: tbtString;
  DDecl: TPSParametersDecl;
  FT: TPMFuncType;
  p: TPSDelphiClassItemMethod;
  i, lOverloads: Longint;
begin
  DDecl := TPSParametersDecl.Create;
  try
    result := ParseMethod(FOwner, FClassName, Decl, DOrgName, DDecl, FT);
    if not result then
    begin
      { a host that asks for it learns what it could not register, as of a property }
      {$IFNDEF DEBUG}if FOwner.FStrictPropertyRegistration then{$ENDIF}
        raise EPSCompilerException.CreateFmt(RPS_UnableToRegister, [Decl]);
      exit;
    end;
    if ft = mftConstructor then
      p := TPSDelphiClassItemConstructor.Create(Self)
    else
      p := TPSDelphiClassItemMethod.Create(self);
    p.OrgName := DOrgName;
    p.Decl.Assign(DDecl);
    p.MethodNo := InvalidVal;
    { an overload after the first of its class is bound by a name of its own }
    if ImportName <> '' then
      p.ImportName := FastUppercase(ImportName)
    else if DDecl.Overload then
    begin
      lOverloads := 0;
      for i := 0 to FClassItems.Count - 1 do
        if (TPSDelphiClassItem(FClassItems[i]).ClassType = p.ClassType) and
          (TPSDelphiClassItem(FClassItems[i]).Name = p.Name) and TPSDelphiClassItem(FClassItems[i]).Decl.Overload then
          Inc(lOverloads);
      if lOverloads > 0 then
        p.ImportName := p.Name + '$' + IntToStr(lOverloads + 1);
    end;
    FClassItems.Add(p);
  finally
    DDecl.Free;
  end;
end;

function TPSDelphiClassItemMethod.GetImportName: tbtString;
begin
  if FImportName <> '' then
    Result := FImportName
  else
    Result := Name;
end;

procedure TPSCompileTimeClass.RegisterProperty(const PropertyName,
  PropertyType: tbtString; PropAC: TPSPropType);
var
  FType: TPSType;
  Param: TPSParameterDecl;
  p: TPSDelphiClassItemProperty;
  PT: tbtString;
begin
  pt := PropertyType;
  p := TPSDelphiClassItemProperty.Create(Self);
  p.AccessType := PropAC;
  p.ReadProcNo := InvalidVal;
  p.WriteProcNo := InvalidVal;
  p.OrgName := PropertyName;
  repeat
    FType := FOwner.FindType(FastUpperCase(grfw(pt)));
    if FType = nil then
    begin
      p.Free;
      // Not an error by default: the stock import units depend on it for types of
      // units a host may not import (e.g. TControl.PopupMenu without Menus). Scripts
      // using such a property get 'Unknown identifier', which is hard to trace back
      // to the registration, hence the opt-in check.
      if FOwner.FStrictPropertyRegistration then
        raise EPSCompilerException.CreateFmt(RPS_UnableToRegisterType,
          [PropertyName + ': ' + PropertyType]);
      Exit;
    end;
    if p.Decl.Result = nil  then p.Decl.Result := FType else
    begin
      param := p.Decl.AddParam;
      Param.OrgName := 'param'+IntToStr(p.Decl.ParamCount);
      Param.aType := FType;
    end;
  until pt = '';
  FClassItems.Add(p);
end;


procedure TPSCompileTimeClass.RegisterPublishedProperties;
var
  p: PPropList;
  i, Count: Longint;
  a: TPSPropType;
begin
  if (Fclass = nil) or (Fclass.ClassInfo = nil) then exit;
  Count := GetTypeData(fclass.ClassInfo)^.PropCount;
  GetMem(p, Count * SizeOf(Pointer));
  GetPropInfos(fclass.ClassInfo, p);
  for i := Count -1 downto 0 do
  begin
    if p^[i]^.PropType^.Kind in [tkLString, tkInteger, tkChar,
      tkEnumeration, tkFloat, tkString, tkSet, tkClass, tkMethod
      {$IFNDEF PS_NOWIDESTRING}, tkWString{$ENDIF}
      {$IFDEF DELPHI2009UP}, tkUString{$ENDIF}] then
    begin
      if (p^[i]^.GetProc <> nil) then
      begin
        if p^[i]^.SetProc = nil then
          a := iptr
        else
          a := iptrw;
      end else
      begin
        a := iptW;
        if p^[i]^.SetProc = nil then continue;
      end;
      // published properties of a type scripts do not know are simply not exposed
      if FOwner.FindType(p^[i]^.PropType^.Name) <> nil then
        RegisterProperty(p^[i]^.Name, p^[i]^.PropType^.Name, a);
    end;
  end;
  FreeMem(p);
end;

function TPSCompileTimeClass.RegisterPublishedProperty(const Name: tbtString): Boolean;
var
  p: PPropInfo;
  a: TPSPropType;
begin
  if (Fclass = nil) or (Fclass.ClassInfo = nil) then
  begin
    Result := False;
    Exit;
  end;
  p := GetPropInfo(fclass.ClassInfo, string(Name));
  if p = nil then
  begin
    Result := False;
    Exit;
  end;
  if (p^.GetProc <> nil) then
  begin
    if p^.SetProc = nil then
      a := iptr
    else
      a := iptrw;
  end else
  begin
    a := iptW;
    if p^.SetProc = nil then
    begin
      result := False;
      exit;
    end;
  end;
  Result := FOwner.FindType(p^.PropType^.Name) <> nil;
  if Result then
    RegisterProperty(p^.Name, p^.PropType^.Name, a);
end;


procedure TPSCompileTimeClass.SetDefaultPropery(const Name: tbtString);
var
  i,h: Longint;
  p: TPSDelphiClassItem;
  s: tbtString;

begin
  s := FastUppercase(name);
  h := MakeHash(s);
  for i := FClassItems.Count -1 downto 0 do
  begin
    p := FClassItems[i];
    if (p.NameHash = h) and (p.Name = s) then
    begin
      if p is TPSDelphiClassItemProperty then
      begin
        if p.Decl.ParamCount = 0 then
          raise EPSCompilerException.CreateFmt(RPS_NotArrayProperty, [Name]);
        FDefaultProperty := I;
        exit;
      end else raise EPSCompilerException.CreateFmt(RPS_NotProperty, [Name]);
    end;
  end;
  raise EPSCompilerException.CreateFmt(RPS_UnknownProperty, [Name]);
end;

function TPSCompileTimeClass.SetNil(var ProcNo: Cardinal): Boolean;
var
  P: TPSExternalProcedure;

begin
  if FNilProc <> InvalidVal then
  begin
    Procno := FNilProc;
    Result := True;
    exit;
  end;
  ProcNo := FOwner.AddUsedFunction2(P);
  P.RegProc := FOwner.AddFunction(ProcHDR);
  P.RegProc.Name := '';
  with P.RegProc.Decl.AddParam do
  begin
    OrgName := 'VarNo';
    aType := FOwner.at2ut(FType);
  end;
  P.RegProc.ImportDecl := 'class:-';
  FNilProc := Procno;
  Result := True;
end;

{ TPSSetType }

function TPSSetType.GetBitSize: Longint;
begin
  case SetType.BaseType of
    btEnum: begin Result := TPSEnumType(setType).HighOrd + 1; end;
    btChar, btAnsiChar, btU8: Result := 256;
  else
    Result := 0;
  end;
end;

function TPSSetType.GetByteSize: Longint;
var
  r: Longint;
begin
  r := BitSize;
  if r mod 8 <> 0 then inc(r, 7);
   Result := r div 8;
end;


{ TPSBlockInfo }

procedure TPSBlockInfo.Clear;
var
  i: Longint;
begin
  for i := WithList.Count -1 downto 0 do
    TPSValue(WithList[i]).Free;
  WithList.Clear;
end;

constructor TPSBlockInfo.Create(Owner: TPSBlockInfo);
begin
  inherited Create;
  FOwner := Owner;
  FWithList := TPSList.Create;
  if FOwner <> nil then
  begin
    FProcNo := FOwner.ProcNo;
    FProc := FOwner.Proc;
  end;
end;

destructor TPSBlockInfo.Destroy;
begin
  Clear;
  FWithList.Free;
  inherited;
end;

{ TPSAttributeTypeField }
procedure TPSAttributeTypeField.SetFieldOrgName(const Value: tbtString);
begin
  FFieldOrgName := Value;
  FFieldName := FastUpperCase(Value);
  FFieldNameHash := MakeHash(FFieldName);
end;

constructor TPSAttributeTypeField.Create(AOwner: TPSAttributeType);
begin
  inherited Create;
  FOwner := AOwner;
end;

{ TPSAttributeType }

function TPSAttributeType.GetField(I: Longint): TPSAttributeTypeField;
begin
  Result := TPSAttributeTypeField(FFields[i]);
end;

function TPSAttributeType.GetFieldCount: Longint;
begin
  Result := FFields.Count;
end;

procedure TPSAttributeType.SetName(const s: tbtString);
begin
  FOrgname := s;
  FName := FastUppercase(s);
  FNameHash := MakeHash(FName);
end;

constructor TPSAttributeType.Create;
begin
  inherited Create;
  FFields := TPSList.Create;
end;

destructor TPSAttributeType.Destroy;
var
  i: Longint;
begin
  for i := FFields.Count -1 downto 0 do
    TPSAttributeTypeField(FFields[i]).Free;
  FFields.Free;
  inherited;
end;

function TPSAttributeType.AddField: TPSAttributeTypeField;
begin
  Result := TPSAttributeTypeField.Create(self);
  FFields.Add(Result);
end;

procedure TPSAttributeType.DeleteField(I: Longint);
var
  Fld: TPSAttributeTypeField;
begin
  Fld := FFields[i];
  FFields.Delete(i);
  Fld.Free;
end;

{ TPSAttribute }
function TPSAttribute.GetValueCount: Longint;
begin
  Result := FValues.Count;
end;

function TPSAttribute.GetValue(I: Longint): PIfRVariant;
begin
  Result := FValues[i];
end;

constructor TPSAttribute.Create(AttribType: TPSAttributeType);
begin
  inherited Create;
  FValues := TPSList.Create;
  FAttribType := AttribType;
end;

procedure TPSAttribute.DeleteValue(i: Longint);
var
  Val: PIfRVariant;
begin
  Val := FValues[i];
  FValues.Delete(i);
  DisposeVariant(Val);
end;

function TPSAttribute.AddValue(v: PIFRVariant): Longint;
begin
  Result := FValues.Add(v);
end;


destructor TPSAttribute.Destroy;
var
  i: Longint;
begin
  for i := FValues.Count -1 downto 0 do
    DisposeVariant(FValues[i]);
  FValues.Free;
  inherited;
end;


procedure TPSAttribute.Assign(Item: TPSAttribute);
var
  i: Longint;
  p: PIfRVariant;
begin
  for i := FValues.Count -1 downto 0 do
  begin
    DisposeVariant(FValues[i]);
  end;
  FValues.Clear;
  FAttribType := Item.FAttribType;
  for i := 0 to Item.FValues.Count -1 do
  begin
    p := DuplicateVariant(Item.FValues[i]);
    FValues.Add(p);
  end;
end;

{ TPSAttributes }

function TPSAttributes.GetCount: Longint;
begin
  Result := FItems.Count;
end;

function TPSAttributes.GetItem(I: Longint): TPSAttribute;
begin
  Result := TPSAttribute(FItems[i]);
end;

procedure TPSAttributes.Delete(i: Longint);
var
  item: TPSAttribute;
begin
  item := TPSAttribute(FItems[i]);
  FItems.Delete(i);
  Item.Free;
end;

function TPSAttributes.Add(AttribType: TPSAttributeType): TPSAttribute;
begin
  Result := TPSAttribute.Create(AttribType);
  FItems.Add(Result);
end;

constructor TPSAttributes.Create;
begin
  inherited Create;
  FItems := TPSList.Create;
end;

destructor TPSAttributes.Destroy;
var
  i: Longint;
begin
  for i := FItems.Count -1 downto 0 do
    TPSAttribute(FItems[i]).Free;
  FItems.Free;
  inherited;
end;

procedure TPSAttributes.Assign(attr: TPSAttributes; Move: Boolean);
var
  newitem, item: TPSAttribute;
  i: Longint;
begin
  for i := ATtr.FItems.Count -1 downto 0 do
  begin
    Item := Attr.Fitems[i];
    if Move then
    begin
      FItems.Add(Item);
      Attr.FItems.Delete(i);
    end else
    begin
      newitem := TPSAttribute.Create(Item.FAttribType );
      newitem.Assign(item);
      FItems.Add(NewItem);
    end;
  end;

end;


function TPSAttributes.FindAttribute(
  const Name: tbtString): TPSAttribute;
var
  h, i: Longint;
  n: tbtString;

begin
  n := FastUpperCase(Name);
  h := MakeHash(n);
  for i := FItems.Count -1 downto 0 do
  begin
    Result := FItems[i];
    if (Result.FAttribType.NameHash = h) and (Result.FAttribType.Name = n) then
      exit;
  end;
  result := nil;
end;

{ TPSParameterDecl }
procedure TPSParameterDecl.SetName(const s: tbtString);
begin
  FOrgName := s;
  FName := FastUppercase(s);
end;

destructor TPSParameterDecl.Destroy;
begin
  DisposeVariant(PIfRVariant(FDefaultValue));
  inherited;
end;


{ TPSParametersDecl }

procedure TPSParametersDecl.Assign(Params: TPSParametersDecl);
var
  i: Longint;
  np, orgp: TPSParameterDecl;
begin
  for i := FParams.Count -1 downto 0 do
    TPSParameterDecl(Fparams[i]).Free;
  FParams.Clear;
  FResult := Params.Result;
  FOverload := Params.Overload;

  for i := 0 to Params.FParams.count -1 do
  begin
    orgp := Params.FParams[i];
    np := AddParam;
    np.OrgName := orgp.OrgName;
    np.Mode := orgp.Mode;
    np.IsConst := orgp.IsConst;
    np.aType := orgp.aType;
    np.DeclarePos:=orgp.DeclarePos;
    np.DeclareRow:=orgp.DeclareRow;
    np.DeclareCol:=orgp.DeclareCol;
    np.HasDefault := orgp.HasDefault;
    if orgp.DefaultValue <> nil then
      np.DefaultValue := DuplicateVariant(PIfRVariant(orgp.DefaultValue));
  end;
end;


function TPSParametersDecl.GetParam(I: Longint): TPSParameterDecl;
begin
  Result := FParams[i];
end;

function TPSParametersDecl.GetParamCount: Longint;
begin
  Result := FParams.Count;
end;

function TPSParametersDecl.AddParam: TPSParameterDecl;
begin
  Result := TPSParameterDecl.Create;
  FParams.Add(Result);
end;

procedure TPSParametersDecl.DeleteParam(I: Longint);
var
  param: TPSParameterDecl;
begin
  param := FParams[i];
  FParams.Delete(i);
  Param.Free;
end;

constructor TPSParametersDecl.Create;
begin
  inherited Create;
  FParams := TPSList.Create;
end;

destructor TPSParametersDecl.Destroy;
var
  i: Longint;
begin
  for i := FParams.Count -1 downto 0 do
    TPSParameterDecl(Fparams[i]).Free;
  FParams.Free;
  inherited;
end;

function TPSParametersDecl.Same(d: TPSParametersDecl): boolean;
var
  i: Longint;
begin
  if (d = nil) or (d.ParamCount <> ParamCount) or (d.Result <> Self.Result) then
    Result := False
  else begin
    for i := 0 to d.ParamCount -1 do
    begin
      if (d.Params[i].Mode <> Params[i].Mode) or (d.Params[i].aType <> Params[i].aType) then
      begin
        Result := False;
        exit;
      end;
    end;
    Result := True;
  end;
end;

{ TPSProceduralType }

constructor TPSProceduralType.Create;
begin
  inherited Create;
  FProcDef := TPSParametersDecl.Create;
end;

destructor TPSProceduralType.Destroy;
begin
  FProcDef.Free;
  inherited;
end;

{ TPSDelphiClassItem }

procedure TPSDelphiClassItem.SetName(const s: tbtString);
begin
  FOrgName := s;
  FName := FastUpperCase(s);
  FNameHash := MakeHash(FName);
end;

constructor TPSDelphiClassItem.Create(Owner: TPSCompileTimeClass);
begin
  inherited Create;
  FOwner := Owner;
  FDecl := TPSParametersDecl.Create;
end;

destructor TPSDelphiClassItem.Destroy;
begin
  FDecl.Free;
  inherited;
end;

{$IFNDEF PS_NOINTERFACES}
{ TPSInterface }

function TPSInterface.CastToType(IntoType: TPSType;
  var ProcNo: Cardinal): Boolean;
var
  P: TPSExternalProcedure;
begin
  if (IntoType <> nil) and (IntoType.BaseType <> btInterface) then
  begin
    Result := False;
    exit;
  end;
  if FCastProc <> InvalidVal then
  begin
    ProcNo := FCastProc;
    Result := True;
    exit;
  end;
  ProcNo := FOwner.AddUsedFunction2(P);
  P.RegProc := FOwner.AddFunction(ProcHDR);
  P.RegProc.Name := '';
  with P.RegProc.Decl.AddParam do
  begin
    OrgName := 'Org';
    aType := Self.FType;
  end;
  with P.RegProc.Decl.AddParam do
  begin
    OrgName := 'TypeNo';
    aType := FOwner.at2ut(FOwner.FindBaseType(btU32));
  end;
  P.RegProc.Decl.Result := FOwner.at2ut(IntoType);

  P.RegProc.ImportDecl := 'class:+';
  FCastProc := ProcNo;
  Result := True;
end;

constructor TPSInterface.Create(Owner: TPSPascalCompiler; InheritedFrom: TPSInterface; Guid: TGuid; const Name: tbtString; aType: TPSType);
begin
  inherited Create;
  FCastProc := InvalidVal;
  FNilProc := InvalidVal;

  FType := aType;
  FOWner := Owner;
  FGuid := GUID;
  Self.InheritedFrom := InheritedFrom;

  FItems := TPSList.Create;
  FName := Name;
  FNameHash := MakeHash(Name);
end;

procedure TPSInterface.SetInheritedFrom(p: TPSInterface);
begin
  FInheritedFrom := p;
end;

destructor TPSInterface.Destroy;
var
  i: Longint;
begin
  for i := FItems.Count -1 downto 0 do
  begin
    TPSInterfaceMethod(FItems[i]).Free;
  end;
  FItems.Free;
  inherited;
end;

function TPSInterface.Func_Call(Index: TPSInterfaceMethod;
  var ProcNo: Cardinal): Boolean;
var
  c: TPSInterfaceMethod;
  P: TPSExternalProcedure;
  s: tbtString;
  i: Longint;
begin
  c := TPSInterfaceMethod(Index);
  if c.FScriptProcNo <> InvalidVal then
  begin
    Procno := c.FScriptProcNo;
    Result := True;
    exit;
  end;
  ProcNo := FOwner.AddUsedFunction2(P);
  P.RegProc := FOwner.AddFunction(ProcHDR);
  P.RegProc.Name := '';
  FOwner.UseProc(C.Decl);
  P.RegProc.Decl.Assign(c.Decl);
  {$IFDEF FPC}
  s := tbtstring('intf:.');
  _PSAppendBytes(s, PS_mi2s(c.AbsoluteProcOffset));
  _PSAppendByte(s, ord(c.CC));
  _PSAppendByte(s, Ord(c.Decl.Result <> nil));
  for i := 0 to C.Decl.ParamCount -1 do
    _PSAppendByte(s, Ord(ParamModeBit(c.Decl.Params[i])));
  {$ELSE}
  s := tbtstring('intf:.') + PS_mi2s(c.AbsoluteProcOffset) + tbtchar(ord(c.CC));
  if c.Decl.Result = nil then
    s := s + #0
  else
    s := s + #1;
  for i := 0 to C.Decl.ParamCount -1 do
  begin
    s := s + ParamModeBit(c.Decl.Params[i]);
  end;
  {$ENDIF}
  P.RegProc.ImportDecl := s;
  C.FScriptProcNo := ProcNo;
  Result := True;
end;

function TPSInterface.Func_Find(const Name: tbtString;
  var Index: TPSInterfaceMethod): Boolean;
var
  H: Longint;
  I: Longint;
  CurrClass: TPSInterface;
  C: TPSInterfaceMethod;
begin
  H := MakeHash(Name);
  CurrClass := Self;
  while CurrClass <> nil do
  begin
    for i := CurrClass.FItems.Count -1 downto 0 do
    begin
      C := CurrClass.FItems[I];
      if (C.NameHash = H) and (C.Name = Name) then
      begin
        Index := c;
        Result := True;
        exit;
      end;
    end;
    CurrClass := CurrClass.FInheritedFrom;
  end;
  Result := False;
end;

function TPSInterface.IsCompatibleWith(aType: TPSType): Boolean;
var
  Temp: TPSInterface;
begin
  if (atype.BaseType = btClass) then // just support it, we'll see what happens
  begin
    Result := true;
    exit;
  end;
  if atype.BaseType <> btInterface then
  begin
    Result := False;
    exit;
  end;
  { every interface is an IUnknown, as in Delphi: IUnknown and IInterface are two script interfaces of
    the one GUID, and another interface descends from one of them or from neither }
  if IsUnknownInterfaceType(FType) then
  begin
    Result := True;
    exit;
  end;
  temp := TPSInterfaceType(atype).FIntf;
  while Temp <> nil do
  begin
    if Temp = Self then
    begin
      Result := True;
      exit;
    end;
    Temp := Temp.FInheritedFrom;
  end;
  Result := False;
end;

procedure TPSInterface.RegisterDummyMethod;
begin
  FItems.Add(TPSInterfaceMethod.Create(self));
end;

function TPSInterface.RegisterMethod(const Declaration: tbtString;
  const cc: TPSCallingConvention): Boolean;
begin
  Result := RegisterMethodEx(Declaration, cc, nil);
end;

function TPSInterface.RegisterMethodEx(const Declaration: tbtString;
  {const} cc: TPSCallingConvention; const CustomParser: TPSPascalParser): Boolean;
var
  M: TPSInterfaceMethod;
  DOrgName: tbtString;
  Func: TPMFuncType;
begin
  M := TPSInterfaceMethod.Create(Self);
//  if not ParseMethodEx(FOwner, '', Declaration, DOrgname, m.Decl, Func, CustomParser) then
  if not ParseMethodExCC(FOwner, '', Declaration, DOrgname, m.Decl, Func, CustomParser, cc) then
  begin
    FItems.Add(m); // in any case, add a dummy item
    Result := False;
    exit;
  end;
  m.FName := FastUppercase(DOrgName);
  m.FOrgName := DOrgName;
  m.FNameHash := MakeHash(m.FName);
  m.FCC := CC;
  m.FScriptProcNo := InvalidVal;
  FItems.Add(M);
  Result := True;
end;


function TPSInterface.SetNil(var ProcNo: Cardinal): Boolean;
var
  P: TPSExternalProcedure;
begin
  Result := True;
  if FNilProc <> InvalidVal then
  begin
    Procno := FNilProc;
    exit;
  end;
  ProcNo := FOwner.AddUsedFunction2(P);
  P.RegProc := FOwner.AddFunction(ProcHDR);
  P.RegProc.Name := '';
  with p.RegProc.Decl.AddParam do
  begin
    Mode := pmInOut;
    OrgName := 'VarNo';
    aType := FOwner.at2ut(Self.FType);
  end;
  P.RegProc.ImportDecl := 'class:-';
  FNilProc := Procno;
end;

{ TPSInterfaceMethod }

constructor TPSInterfaceMethod.Create(Owner: TPSInterface);
begin
  inherited Create;
  FDecl := TPSParametersDecl.Create;
  FOwner := Owner;
  FOffsetCache := InvalidVal;
end;

function TPSInterfaceMethod.GetAbsoluteProcOffset: Cardinal;
var
  ps: TPSInterface;
begin
  if FOffsetCache = InvalidVal then
  begin
    FOffsetCache := FOwner.FItems.IndexOf(Self);
    ps := FOwner.FInheritedFrom;
    while ps <> nil do
    begin
      FOffsetCache := FOffsetCache + ps.FItems.Count;
      ps := ps.FInheritedFrom;
    end;
  end;
  result := FOffsetCache;
end;


destructor TPSInterfaceMethod.Destroy;
begin
  FDecl.Free;
  inherited;
end;
{$ENDIF}

{ TPSVariantType }

function TPSVariantType.GetDynInvokeParamType(Owner: TPSPascalCompiler) : TPSType;
begin
  Result := Owner.at2ut(FindAndAddType(owner, '!OPENARRAYOFVARIANT', 'array of Variant'));
end;

function TPSVariantType.GetDynInvokeProcNo(Owner: TPSPascalCompiler; const Name: tbtString;
  Params: TPSParameters): Cardinal;
begin
  Result := Owner.FindSystemProc('IdispatchInvoke');
end;

function TPSVariantType.GetDynIvokeResulType(
  Owner: TPSPascalCompiler): TPSType;
begin
  Result := Owner.FindType('VARIANT');
end;

function TPSVariantType.GetDynIvokeSelfType(Owner: TPSPascalCompiler): TPSType;
begin
  Result := Owner.at2ut(Owner.FindType('IDISPATCH'));
end;


{ TPSExternalClass }
function TPSExternalClass.SetNil(var ProcNo: Cardinal): Boolean;
begin
  ProcNo := 0;
  Result := False;
end;

constructor TPSExternalClass.Create(Se: TIFPSPascalCompiler; TypeNo: TPSType);
begin
  inherited Create;
  Self.SE := se;
  Self.FTypeNo := TypeNo;
end;

function TPSExternalClass.Func_Call(Index: Cardinal;
  var ProcNo: Cardinal): Boolean;
begin
  ProcNo := 0;
  Result := False;
end;

function TPSExternalClass.Func_Find(const Name: tbtString;
  var Index: Cardinal): Boolean;
begin
  Index := 0;
  Result := False;
end;

function TPSExternalClass.IsCompatibleWith(
  Cl: TPSExternalClass): Boolean;
begin
  Result := False;
end;

function TPSExternalClass.SelfType: TPSType;
begin
  Result := nil;
end;

function TPSExternalClass.CastToType(IntoType: TPSType;
  var ProcNo: Cardinal): Boolean;
begin
  ProcNo := 0;
  Result := False;
end;

function TPSExternalClass.CompareClass(OtherTypeNo: TPSType;
  var ProcNo: Cardinal): Boolean;
begin
  ProcNo := 0;
  Result := false;
end;

function TPSExternalClass.ClassFunc_Find(const Name: tbtString; var Index: Cardinal): Boolean;
begin
  Index := 0;
  result := false;
end;

function TPSExternalClass.ClassFunc_Call(Index: Cardinal; var ProcNo: Cardinal): Boolean;
begin
  ProcNo := 0;
  result := false;
end;


{ TPSValueProcVal }

destructor TPSValueProcVal.Destroy;
begin
  FProcNo.Free;
  inherited;
end;


{

Internal error counter: 00020 (increase and then use)

}
end.

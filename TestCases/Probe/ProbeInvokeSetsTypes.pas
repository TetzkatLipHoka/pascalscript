unit ProbeInvokeSetsTypes;
{ In a unit interface so that RTTI can find the types by name. }

interface

type
  TEnum20 = (e0, e1, e2, e3, e4, e5, e6, e7, e8, e9, e10, e11, e12, e13, e14, e15, e16, e17, e18, e19);
  TSet20 = set of TEnum20;
  TEnum44 = (f0, f1, f2, f3, f4, f5, f6, f7, f8, f9, f10, f11, f12, f13, f14, f15, f16, f17, f18, f19,
    f20, f21, f22, f23, f24, f25, f26, f27, f28, f29, f30, f31, f32, f33, f34, f35, f36, f37, f38, f39,
    f40, f41, f42, f43);
  TSet44 = set of TEnum44;
  TCB = procedure(var x, y: Integer);

implementation

end.

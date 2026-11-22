#include "etoh.pov"

#declare R = 6;
#for (i, 0, 5)
  object {
    mol_0
    translate mol_0_center
    translate <R*cos(i*60), R*sin(i*60), 0>
  }
#end
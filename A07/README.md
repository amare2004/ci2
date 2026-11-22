# A07 - Number 2
This assignment creates `etoh6.pov`, in which six ethanol molecules are placed at the vertices of a regular hexagon.

## How to verify the assignment
Clone the repository from GitHub and go to the correct directory.
```bash
git clone git@github.com:amare2004/ci2.git
cd ci2/A07
```
Make sure that Open Babel and POV-Ray are installed
```bash
sudo apt update
sudo apt install openbabel povray
```

Make sure that the file contains all the assignment files. The `etoh.smi` file contains the SMILES code as `OCC ethanol`. Convert the file to POV-Ray format and downloading the include file.
```bash
obabel -ismi etoh.smi -opov --gen3D -O etoh.pov
curl -L https://raw.githubusercontent.com/openbabel/openbabel/master/data/babel_povray3.inc \
  -o babel_povray3.inc
```
Generate the image in the `etoh6.pov` file. It includes
`etoh.pov` and translates six instances of mol_0 to the vertices of a regular hexagon. 
```bash
povray +Ietoh6.pov +Oetoh6.png +W1200 +H900 +FN +A
```
The image can be viewed and verified in the generated PNG file `etoh6.png`.

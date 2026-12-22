# Solo French harpsichord recordings

Seven original files, three players, two composers and 86 min 41 s of audio. These recordings contain performed audio only. The sources provide no individual key-downs, voice labels, fingering or ornament annotations. François Couperin's fifth prelude occurs in two readings and belongs to a single work group in a work-held-out comparison.

David Joseph Stith supplies the following five files under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Their total duration is 82 min 13 s. The listings identify the harpsichord builder as Gerald Self. The Ordre and Bauyn pages specify a Franco-Flemish instrument built in 2020.

| Local file | Work and recording page | IMSLP recording | Seconds |
|---|---|---|---:|
| stith-couperin.mp3 | François Couperin, [L'Art de toucher le clavecin, complete](https://imslp.org/wiki/L%27Art_de_toucher_le_clavecin_%28Couperin%2C_Fran%C3%A7ois%29) | 682555 | 905.966 |
| stith-fcouperin-ordre1.mp3 | François Couperin, [Pièces de clavecin, Livre 1, Ordre I, complete](https://imslp.org/wiki/Pi%C3%A8ces_de_clavecin,_Livre_1_%28Couperin,_Fran%C3%A7ois%29) | 903577 | 3008.981 |
| stith-lcouperin-1.mp3 | Louis Couperin, [Bauyn manuscript, unmeasured prelude 1](https://imslp.org/wiki/Pi%C3%A8ces_de_clavecin_du_manuscrit_Bauyn_%28Couperin,_Louis%29) | 900195 | 464.000 |
| stith-lcouperin-2.mp3 | Louis Couperin, [Bauyn manuscript, unmeasured prelude 2](https://imslp.org/wiki/Pi%C3%A8ces_de_clavecin_du_manuscrit_Bauyn_%28Couperin,_Louis%29) | 900196 | 254.987 |
| stith-lcouperin-3.mp3 | Louis Couperin, [Bauyn manuscript, unmeasured prelude 3](https://imslp.org/wiki/Pi%C3%A8ces_de_clavecin_du_manuscrit_Bauyn_%28Couperin,_Louis%29) | 900197 | 299.185 |

## Separate share-alike sources

The two performances below remain separate from the CC0 collection. Retain attribution, license links and any change notices. Share adaptations under the applicable share-alike terms. The files in this study are byte-for-byte copies of the openly posted recordings, with local filenames.

- **schroeter-fcouperin-5.ogg**, 139.680 s. [Robert Schröter, François Couperin, Cinquième Prélude](https://commons.wikimedia.org/wiki/File:Couperin_Cinquieme_Prelude_Ordinaire.ogg), uploaded by Rs newhouse. Harpsichord using a reconstruction of tempérament ordinaire. [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/), one of the alternatives on the source page.
- **cueva-lcouperin-12.mp3**, 128.119 s. [María Cueva Méndez, Louis Couperin, Prélude non mesuré No. 12 in F](https://imslp.org/wiki/Pi%C3%A8ces_de_clavecin_du_manuscrit_Bauyn_%28Couperin,_Louis%29), IMSLP 806196, La Cueva del Piano, 2022. [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The page identifies the performance as solo harpsichord and specifies a Dowd harpsichord. The performer profile has a generic piano tag. A listening check at 32 s confirmed the plucked keyboard sound.

## Reproduce the exact files

Run in a fresh directory with curl. Each URL below supplied the corresponding original file. The IMSLP recording IDs above identify them if a file server changes. All files passed ffprobe inspection and a complete ffmpeg decode with errors fatal. All have two channels. The first two Stith files and the Schröter recording are 44.1 kHz, the remaining files 48 kHz.

~~~sh
curl -fLsS 'https://ks15.imslp.org/files/imglnks/usimg/f/f0/IMSLP682555-PMLP9374-couperin_art_de_toucher_eq.mp3' -o stith-couperin.mp3
curl -fLsS 'https://s9.imslp.org/files/imglnks/usimg/0/07/IMSLP903577-PMLP200272-couperin_premiere_ordre_cd.mp3' -o stith-fcouperin-ordre1.mp3
curl -fLsS 'https://ks15.imslp.org/files/imglnks/usimg/1/1e/IMSLP900195-PMLP251969-louis_couperin_prelude_non_mesures_1.mp3' -o stith-lcouperin-1.mp3
curl -fLsS 'https://ks15.imslp.org/files/imglnks/usimg/c/c2/IMSLP900196-PMLP251969-louis_couperin_prelude_non_mesures_2.mp3' -o stith-lcouperin-2.mp3
curl -fLsS 'https://ks15.imslp.org/files/imglnks/usimg/b/bd/IMSLP900197-PMLP251969-louis_couperin_prelude_non_mesures_3.mp3' -o stith-lcouperin-3.mp3
curl -fLsS 'https://upload.wikimedia.org/wikipedia/commons/8/80/Couperin_Cinquieme_Prelude_Ordinaire.ogg' -o schroeter-fcouperin-5.ogg
curl -fLsS 'https://ks15.imslp.org/files/imglnks/usimg/7/7a/IMSLP806196-PMLP251969-PreludeNonMesureeFmajor.mp3' -o cueva-lcouperin-12.mp3
shasum -a 256 --check <<'HASHES'
36f18303dd8934732c7f03b9b984a6f6ecac898831d989dad794df77507cef5a  cueva-lcouperin-12.mp3
6e9319d5daaa29994c7951f4606ea97d4e03e32c67003332f2828fa0e69031bd  stith-couperin.mp3
ed264cc1c0ee97b532d84d26b4ac7400e1a7414f1e8f1d75a34cb4f6abd8f369  stith-fcouperin-ordre1.mp3
6e83e0b2b2342d0b45af50a15bbba819158cd6380522b31447e97ed56f9b7e47  stith-lcouperin-1.mp3
2460f95da54f9f8ea111e55cda40d87ec4e5ddff1d0e17a91fd64084d0eefab4  stith-lcouperin-2.mp3
0dee307fa7a71e5845e841cefb080d85bc9078ce27573f99d4f4537e86c6ec95  stith-lcouperin-3.mp3
331fca7201dc5e6ad533db44a7b672305d29dd2bf6e8fd2d0b9a689422f66e45  schroeter-fcouperin-5.ogg
HASHES
~~~

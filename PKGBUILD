# SPDX-License-Identifier: 0BSD
pkgname=pocketbard
pkgver=3.2.4
pkgrel=1
_build=245
pkgdesc='Interactive music and ambience for tabletop RPG sessions'
arch=('x86_64')
url='https://www.pocketbard.app/'
license=('LicenseRef-Proprietary')
depends=('glibc' 'gcc-libs' 'alsa-lib' 'fontconfig' 'freetype2' 'libglvnd'
         'libx11' 'libxext' 'libxi' 'libxrender' 'libxtst' 'zlib')
options=('!strip' '!debug')
source=("https://downloads.pocketbard.app/desktop/releases/v${pkgver}-b${_build}/pocketbard-${pkgver}-${_build}-linux-amd64.tar.gz")
sha256sums=('1fdb3f6881b43a604ac8edef12123392fbf5be79d421abe539f38a45a789ee61')

package() {
  cd "${srcdir}/pocketbard-${pkgver}"
  install -dm755 "${pkgdir}/usr/lib/pocketbard" "${pkgdir}/usr/bin"
  cp -a --no-preserve=ownership bin lib "${pkgdir}/usr/lib/pocketbard/"
  ln -s ../lib/pocketbard/bin/pocketbard "${pkgdir}/usr/bin/pocketbard"
  cp -a --no-preserve=ownership share "${pkgdir}/usr/"
  sed -i 's|^Exec=.*|Exec=pocketbard|' \
    "${pkgdir}/usr/share/applications/com.pocketbard.pocketbard.desktop"
}

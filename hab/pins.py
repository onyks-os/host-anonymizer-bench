"""What a campaign is pinned to (methodology section 1). Change only with a new campaign."""

from __future__ import annotations

from pathlib import Path

METHODOLOGY = "0.1"

IMAGE = Path("target/images/parrot-home-7.5/Parrot-home-7.5_amd64.qcow2")
#: SHA-512 of the decompressed official image (docs/guest-image.md).
IMAGE_DIGEST = (
    "sha512:129ff8d139e4f007f6e4d4ce139cdc49bd21680e96a17d412a4158c1ab29a3b6"
    "a3d2d2ef375f41f83c45091fd2a233b0078212008a761d86ee5b26f103eda9b8"
)
#: The image boots with UEFI only.
FIRMWARE = (Path("/usr/share/edk2/ovmf/OVMF_CODE.fd"), Path("/usr/share/edk2/ovmf/OVMF_VARS.fd"))

TTP_COMMIT = "1bc6de3"
TTP_DEB = Path("target/packages/transparent-tor-proxy_0.5.2_all.deb")
TTP_DEB_SHA256 = "1fc4575fae1130dd3a6103b90bd0c036a1725549418629b84b39951b221b57c0"

#: QEMU user-mode network, with a documentation IPv6 prefix advertised so every tool
#: meets IPv6 on the link (methodology section 2).
NIC = "user,ipv6-prefix=2001:db8:1::,ipv6-prefixlen=64"

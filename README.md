# fastflowlm for openSUSE (OBS package)

openSUSE packaging of [FastFlowLM](https://github.com/ROCm/FastFlowLM) —
an NPU-first LLM runtime for AMD Ryzen AI (XDNA2) NPUs.

The RPM builds **only the MIT-licensed CLI/server**. Proprietary NPU engine
libraries and xclbins are **not** stored on OBS; after install, fetch them
from the matching upstream GitHub release:

```bash
sudo fastflowlm-fetch-kernels
```

Those binaries are covered by upstream `TERMS.md` (personal / non-commercial,
or commercial while annual revenue is at or below USD 10 million).

Depends on the companion [`xrt`](https://build.opensuse.org/package/show/home:VlastimilHudecek/xrt)
package in this project (XRT 2.21.75 + XDNA shim).

**OBS page:** <https://build.opensuse.org/package/show/home:VlastimilHudecek/fastflowlm>

## Install (openSUSE Tumbleweed)

```bash
zypper addrepo https://download.opensuse.org/repositories/home:/VlastimilHudecek/openSUSE_Tumbleweed/home:VlastimilHudecek.repo
zypper refresh
zypper install fastflowlm
sudo fastflowlm-fetch-kernels
```

Needs kernel ≥ 6.14 (in-tree `amdxdna`), current `linux-firmware`, and a
Ryzen AI XDNA2 NPU. After install, log out/in so the memlock limits.d
drop-in applies, then:

```bash
flm validate
xrt-smi examine
flm run llama3.2:1b
```

## Regenerating the cargo vendor tarball

`tokenizers-cpp` fetches crates.io at build time. OBS workers have no
network, so `fastflowlm-cargo-vendor.tar.gz` (Source1) vendors those
crates. Rebuild it when `third_party/tokenizers-cpp/rust/Cargo.toml`
changes:

```bash
cd third_party/tokenizers-cpp/rust
cargo generate-lockfile
cargo vendor --locked vendor
tar czf fastflowlm-cargo-vendor.tar.gz Cargo.lock vendor
```

## Note

I am **not** the developer of this software — I only maintain the openSUSE
package here on OBS. For bug reports and feature requests regarding the
software itself, please use the upstream issue tracker.

## Upstream

<https://github.com/ROCm/FastFlowLM>

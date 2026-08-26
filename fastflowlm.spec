#
# spec file for package fastflowlm
#
# Copyright (c) 2026 Vlastimil Hudecek <vlastimil.hudecek199@gmail.com>
#
# All modifications and additions to the file contributed by third parties
# remain the property of their copyright owners, unless otherwise agreed
# upon. The license for this file, and modifications and additions to the
# file, is the same license as for the package it self, unless a different
# license is required by upstream or is preempted by law.
#

Name:           fastflowlm
Version:        1.0.2
Release:        0
Summary:        NPU-first LLM runtime for AMD Ryzen AI
License:        MIT
Group:          System/Daemons
URL:            https://github.com/ROCm/FastFlowLM
Source0:        %{name}-%{version}.tar.gz
# Vendored crates.io deps for third_party/tokenizers-cpp/rust (OBS has no network).
Source1:        %{name}-cargo-vendor.tar.gz
Source2:        fastflowlm-fetch-kernels
Source3:        flm
# Ryzen AI XDNA2 NPUs (Strix / Strix Halo / Kraken) are x86_64-only; the
# sources also compile AVX2/AVX-512 kernels.
ExclusiveArch:  x86_64

BuildRequires:  cmake
BuildRequires:  gcc-c++
BuildRequires:  cargo
BuildRequires:  rust
BuildRequires:  pkgconfig
BuildRequires:  pkgconfig(xrt)
BuildRequires:  pkgconfig(uuid)
BuildRequires:  pkgconfig(libavformat)
BuildRequires:  pkgconfig(libavcodec)
BuildRequires:  pkgconfig(libavutil)
BuildRequires:  pkgconfig(libswscale)
BuildRequires:  pkgconfig(libswresample)
BuildRequires:  pkgconfig(libcurl)
BuildRequires:  pkgconfig(fftw3)
BuildRequires:  pkgconfig(fftw3f)
BuildRequires:  pkgconfig(fftw3l)
BuildRequires:  pkgconfig(readline)
BuildRequires:  pkgconfig(ncursesw)
BuildRequires:  libboost_headers-devel
BuildRequires:  libboost_program_options-devel

Requires:       xrt
Requires:       libxrt_driver_xdna.so.2()(64bit)
Requires:       curl
Requires:       tar
Requires:       zstd
Requires:       binutils

%description
FastFlowLM (FLM) is an NPU-first runtime for running large language
models — including vision, audio, embedding and MoE — on AMD Ryzen AI
NPUs (XDNA2: Strix, Strix Halo, Kraken). Think Ollama, but built for
the NPU rather than a GPU.

This package builds the MIT-licensed CLI/server only. Proprietary NPU
engine libraries and xclbins are not shipped on OBS; after install run
`sudo fastflowlm-fetch-kernels` to download them from the matching
upstream GitHub release. See TERMS.md for those binaries' terms
(personal / non-commercial, or commercial under a USD 10M revenue cap).

%prep
%autosetup -p1
tar -C third_party/tokenizers-cpp/rust -xf %{SOURCE1}
mkdir -p third_party/tokenizers-cpp/rust/.cargo
cat > third_party/tokenizers-cpp/rust/.cargo/config.toml << 'EOF'
[source.crates-io]
replace-with = "vendored-sources"

[source.vendored-sources]
directory = "vendor"
EOF

# Proprietary engines/xclbins are excluded from the OBS tarball. Create
# link-time stubs so flm still records NEEDED entries; the real .so files
# are installed later by fastflowlm-fetch-kernels.
mkdir -p src/lib/xrt src/xclbins
for lib in \
    q4_npu_eXpress llama_npu qwen2_npu qwen2vl_npu qwen3_npu qwen3vl_npu \
    qwen3_5vl_npu qwen3_5_omni_npu qwen3_6_moe_npu gemma_npu gemma_text_npu \
    gemma4e_npu gpt_oss_npu whisper_npu gemma_embedding lfm2_npu phi4_npu \
    nanbeige_npu dequant gemm lm_head mha aiebu
do
    gcc -shared -fPIC -Wl,-soname,lib${lib}.so -o src/lib/xrt/lib${lib}.so -x c /dev/null
done
# Prefer the system aiebu from xrt-devel when present.
if [ -e %{_libdir}/libaiebu.so ] || [ -e %{_libdir}/libaiebu.a ]; then
    rm -f src/lib/xrt/libaiebu.so
    ln -sf %{_libdir}/libaiebu.so src/lib/xrt/libaiebu.so 2>/dev/null || true
fi

%build
cd src
%cmake \
  -DCMAKE_BUILD_TYPE=Release \
  -DFLM_VERSION=%{version} \
  -DNPU_VERSION=32.0.203.304 \
  -DCMAKE_XCLBIN_PREFIX=%{_datadir}/flm \
  -DCMAKE_INSTALL_LIBDIR=%{_lib}/flm \
  -DTOKENIZERS_CPP_CARGO_FLAGS=--offline \
  -DCMAKE_EXE_LINKER_FLAGS="-Wl,--as-needed -Wl,--unresolved-symbols=ignore-all -Wl,-z,now"
%cmake_build

%install
cd src
%cmake_install
# Do not ship link-time stubs; the fetch script installs the real engines.
rm -f %{buildroot}%{_libdir}/flm/lib*.so
rmdir %{buildroot}%{_libdir}/flm 2>/dev/null || true
install -d %{buildroot}%{_libdir}/flm
install -d %{buildroot}%{_datadir}/flm
mv %{buildroot}%{_bindir}/flm %{buildroot}%{_bindir}/flm-real
sed -e 's|@VERSION@|%{version}|g' %{SOURCE2} > fastflowlm-fetch-kernels
install -D -m 0755 fastflowlm-fetch-kernels %{buildroot}%{_bindir}/fastflowlm-fetch-kernels
install -D -m 0755 %{SOURCE3} %{buildroot}%{_bindir}/flm
install -D -m 0644 /dev/null %{buildroot}%{_sysconfdir}/security/limits.d/50-fastflowlm.conf
cat > %{buildroot}%{_sysconfdir}/security/limits.d/50-fastflowlm.conf << 'EOF'
# FastFlowLM / XRT mmap the NPU BAR (~64 MiB). Default memlock is too small.
*    soft    memlock    unlimited
*    hard    memlock    unlimited
EOF

%post
if [ ! -e %{_libdir}/flm/libllama_npu.so ]; then
    echo "fastflowlm: proprietary NPU engines are not included in this package."
    echo "Run: sudo fastflowlm-fetch-kernels"
fi

%files
%license LICENSE_RUNTIME.txt
%doc README.md TERMS.md docs/linux-getting-started.md
%{_bindir}/flm
%{_bindir}/flm-real
%{_bindir}/fastflowlm-fetch-kernels
%dir %{_libdir}/flm
%dir %{_datadir}/flm
%{_datadir}/flm/model_list.json
%{_datadir}/flm/model_info.json
%dir %{_sysconfdir}/security
%dir %{_sysconfdir}/security/limits.d
%config(noreplace) %{_sysconfdir}/security/limits.d/50-fastflowlm.conf

%changelog

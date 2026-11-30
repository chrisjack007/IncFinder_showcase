# IncFinder

Assign plasmid incompatibility groups to records in a FASTA or FASTQ file. Gzip input is supported.

<a id="quick-install"></a>
## Choose your installation route

| Platform | Entry point | New device | Prepared device |
| --- | --- | --- | --- |
| Native Linux | Launcher | [Install from scratch](tutorial.en.md#linux-script-fresh) | [Use existing components](tutorial.en.md#linux-script-reuse) |
| Native Linux | Native CLI | [Install from scratch](tutorial.en.md#linux-cli-fresh) | [Use existing components](tutorial.en.md#linux-cli-reuse) |
| Docker | Launcher | [Install from scratch](tutorial.en.md#docker-script-fresh) | [Use existing components](tutorial.en.md#docker-script-reuse) |
| Docker | Native CLI | [Install from scratch](tutorial.en.md#docker-cli-fresh) | [Use existing components](tutorial.en.md#docker-cli-reuse) |

<a id="start"></a>

[Launcher commands](script.en.md) · [Native commands](cli.en.md)



[Get the launcher or the signed release](downloads.en.md)

[Common input, batch, output and threshold commands](usage.en.md)

<a id="example"></a>
## Read your first result

| Record | Length | Stage1 | Inc call |
| --- | --- | --- | --- |
| `test_frag_000000001` | 889 bp | Pass | `IncFIA;IncFIB;IncFII` |
| `test_frag_000000002` | 901 bp | Reject | `Inc Unclassified` |

NTv3 encodes each DNA record. The first random forest gates records at 0.5. For records that pass, a second forest estimates probabilities for 21 plasmid incompatibility groups. More than one group can reach its cutoff.

[Download reads.fasta](examples/reads.fasta) · [Results and cutoffs](usage.en.md)

<a id="resources"></a>
## Reference material

| Task | Go to |
| --- | --- |
| Find one platform file and obtain the licensed model | [Download and install](downloads.en.md) |
| Inspect inputs, change thresholds or choose outputs | [Commands and results](usage.en.md) |
| Follow a complete terminal session | [Terminal screenshots](tutorial.en.md) |
| Check resource use and timings | [Hardware and benchmarks](benchmark.en.md) |

<a id="wsl2"></a>
<a id="linux"></a>
[Native Linux](tutorial.en.md#linux)

<a id="docker"></a>
[Docker](tutorial.en.md#docker)

<a id="hardware"></a>
[Hardware requirements and tested systems](benchmark.en.md#hardware)

<a id="performance"></a>
[Stage timings and optimization priorities](benchmark.en.md#performance)

<a id="assets"></a>
[All 50 release downloads](downloads.en.md#assets)

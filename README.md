# WWII Fleets · Denmark Strait

The Denmark Strait, 24 May 1941: a model exhibit of Hood, Prince of Wales, Prinz Eugen and Bismarck, plus a battle replay that follows the historical timeline.

**English** | [中文](README.zh-CN.md)

Repository: <https://github.com/animagus32/ww2-fleet-denmark> ·
Live site: <https://animagus32.github.io/ww2-fleet-denmark/>

WWII Fleets · Denmark Strait is a standalone repository of the WWII Fleets project. It shares one browser kernel with the other scenes — see [ww2-fleet-core](https://github.com/animagus32/ww2-fleet-core).

## Pages

| Page | Contents |
| --- | --- |
| [Denmark Strait Fleet Exhibit](denmark-fleet.html) | Ships, seaplanes and archival photographs |
| [Denmark Strait Battle Replay](denmark-strait.html) | Chart, shipboard views and historical timeline |

## Running locally

Requires Python 3.13, `make` and a modern browser with WebGL 2 and JSON module imports. The front end uses plain HTML, CSS and JavaScript modules, so there is no build step.

```sh
make setup
make run
```

Open <http://127.0.0.1:8023/>. The server only listens on the loopback interface; run `make run PORT=8024` to use another port.

This repository does not provide a large-model decision endpoint; the pages only need the local static server.

## Offline exhibits

The offline exhibits pack the page, the models, the textures and the audio into a single HTML file that opens straight from the browser. This repository ships the following offline exhibits: `denmark-fleet.html`, `denmark-strait.html`.

```sh
denmark-fleet: ## 导出丹麦海峡离线展览和回放
	$(PYTHON) tools/export_denmark.py
```

Every exhibit is also distributed as a GitHub Release attachment. The Blender projects are not part of the release; the rebuild commands live in the modelling notes under [tools/blender/](tools/blender/).

## Development and modelling

```sh
make check
```

This runs the Python and Node.js tests and checks the working diff for whitespace problems.

- Page logic, exhibits and replays, the WebGL scenes and the bilingual interface. [lib/](lib/)
- The GLB models, textures, audio and third-party runtime libraries the pages read. [runtime/](runtime/)
- The offline export scripts, the Blender sources and the modelling notes. [tools/](tools/)
- The Node tests for battles, scenes and replays, and the Python service and export checks. [tests/](tests/)

The modelling notes record the archival basis, the reconstruction choices and the rebuild commands. The native Blender projects (`.blend`) are large and are not published with the repository; they can be rebuilt from the sources. Running the pages and exporting the offline exhibits uses the assets under `runtime/`.

## Modelling notes

| Document | English | 中文 |
| --- | --- | --- |
| Denmark Strait · modelling notes | [English](tools/blender/denmark/README.md) | [中文](tools/blender/denmark/README.zh-CN.md) |


## Kernel snapshot

This repository carries a snapshot of [ww2-fleet-core](https://github.com/animagus32/ww2-fleet-core): 958db764ff2e046cc35088f19f5c0f91661795fa. The kernel files sit at **the same relative paths**, so module references and asset manifests need no rewriting.

- Snapshot manifest: [vendor/core-manifest.json](vendor/core-manifest.json) (per-file sha256)
- Shared sea textures: `runtime/fleet/`; the third-party runtime and its licences: `runtime/vendor/`

Change the kernel in the project workspace and re-materialise this repository; do not edit the snapshot files here.

## Sources, credits and licence

The exhibit pages and the matching Blender notes list the photographs, models and reference material they rely on. When reusing third-party assets, follow the licence and attribution of the original work. The original code in this repository is MIT licensed — see [LICENSE](LICENSE); third-party assets keep their own terms.

- The browser runtime licences ship with the library files. [Three.js](runtime/vendor/three.LICENSE) · [meshoptimizer](runtime/vendor/meshoptimizer.LICENSE)
- Reference model credits and download sources: [参考模型/](参考模型/) (the folder name is kept from the source project).

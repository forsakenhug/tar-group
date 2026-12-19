# Tar Group

See what occupies an npm tarball before moving files or changing a package's public paths.

```sh
npm pack --ignore-scripts
python tar_group.py my-package-1.0.0.tgz
```

Tar Group reports the archive's packed size, raw regular-file bytes by category (source maps, custom element manifests, skills, JavaScript, other), exact duplicate paths, and extra **raw** bytes represented by those duplicates. The packed size is for the whole archive; duplicate raw bytes are not estimated download savings. Removing a duplicate may still break a published path. It never extracts files or runs package scripts.

Python 3.10+, standard library only. Defaults to 512 MiB of regular-file data; use `--max-unpacked-mib` to change that. Reports size, not install compatibility or CDN traffic.

```sh
python -m unittest -v
```

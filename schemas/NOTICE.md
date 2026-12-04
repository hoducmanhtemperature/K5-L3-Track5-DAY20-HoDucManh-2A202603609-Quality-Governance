# Nguồn và giấy phép schema

Các tệp OpenLineage giữ nguyên nội dung nguồn, theo giấy phép Apache-2.0 trong [LICENSE-OpenLineage](LICENSE-OpenLineage).

- [OpenLineage 2-0-2](https://openlineage.io/spec/2-0-2/OpenLineage.json) mô tả RunEvent.
- [ColumnLineageDatasetFacet 1-2-0](https://openlineage.io/spec/facets/1-2-0/ColumnLineageDatasetFacet.json) mô tả ánh xạ cột.
- [DatasetVersionDatasetFacet 1-0-0](https://openlineage.io/spec/facets/1-0-0/DatasetVersionDatasetFacet.json) tham chiếu [OpenLineage 1-0-2](https://openlineage.io/spec/1-0-2/OpenLineage.json). Cả hai được nạp từ thư mục này khi kiểm offline.
- [ParentRunFacet 1-2-0](https://openlineage.io/spec/facets/1-2-0/ParentRunFacet.json) và [JobTypeJobFacet 2-0-4](https://openlineage.io/spec/facets/2-0-4/JobTypeJobFacet.json) dùng ở S11–S12 để mô tả quan hệ DAG ↔ task và loại job.
- [Schema ODCS 3.2.0](https://github.com/bitol-io/open-data-contract-standard/blob/v3.2.0/schema/odcs-json-schema-v3.2.0.json) dùng ở S2 theo giấy phép nguồn Apache-2.0. `odcs-subset-3.2.0.json` là tập con tự soạn theo đặc tả ODCS.
- `envelope.schema.json` và `day19-run-manifest.schema.json` theo MIT của lab. `day19-upstream-manifest.schema.json` được chép từ `Day19-Lakehouse/lab/docs/manifest.schema.json` theo MIT của Day 19.

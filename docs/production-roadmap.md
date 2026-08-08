# Production Roadmap

## Phase 1: Backend Foundation

- Supabase Auth integration
- PostGIS farm boundary storage
- Farm and crop season APIs
- Rule-based health score
- Rule-based recommendations
- API documentation through FastAPI OpenAPI

## Phase 2: Data Pipeline

- NASA POWER weather sync
- Sentinel-2 metadata ingestion
- NDVI processing job interface
- Processing job tracking
- Alerts generated from health score changes

## Phase 3: Real GIS Processing

- Raster download and validation
- Cloud masking
- Farm boundary clipping
- NDVI, NDWI, EVI calculations
- Farm-level zonal statistics
- Processed raster storage

## Phase 4: ML

- Historical feature table
- Yield model training pipeline
- Irrigation prediction model
- Disease risk model
- Model registry and versioning
- SHAP explanations

## Phase 5: Product

- Flutter farmer app
- Admin dashboard
- Push notifications
- Local language support
- Reports
- Monitoring and backups

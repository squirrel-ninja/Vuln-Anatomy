-- Retro-hunt for GHSA-5948-5q78-cvg6 (pretalx stored XSS, Class A), read-only.
-- Run against a COPY or a read replica of the pretalx database (PostgreSQL or SQLite).
-- 1) proposal text that carries htmx attributes or raw script/event-handler HTML
SELECT 'proposal-text' AS finding, s.code, e.slug AS event, s.title
FROM submission_submission s JOIN event_event e ON e.id = s.event_id
WHERE lower(coalesce(s.abstract, '') || ' ' || coalesce(s.description, '') || ' ' || coalesce(s.notes, ''))
      LIKE '%hx-%'
   OR lower(coalesce(s.abstract, '') || ' ' || coalesce(s.description, '') || ' ' || coalesce(s.notes, ''))
      LIKE '%<script%';
-- 2) proposal resources with types the fix no longer accepts and a browser can execute
SELECT 'resource-file' AS finding, s.code, r.resource
FROM submission_resource r JOIN submission_submission s ON s.id = r.submission_id
WHERE lower(r.resource) LIKE '%.js' OR lower(r.resource) LIKE '%.mjs'
   OR lower(r.resource) LIKE '%.html' OR lower(r.resource) LIKE '%.htm'
   OR lower(r.resource) LIKE '%.xhtml' OR lower(r.resource) LIKE '%.svg'
   OR lower(r.resource) LIKE '%.xml';

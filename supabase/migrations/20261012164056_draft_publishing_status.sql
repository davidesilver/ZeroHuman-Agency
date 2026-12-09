-- Keep the temporary publication reservation in step with Postiz.
ALTER TYPE public.draft_status ADD VALUE IF NOT EXISTS 'publishing';

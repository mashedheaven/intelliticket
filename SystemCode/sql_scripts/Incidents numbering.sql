CREATE SEQUENCE IF NOT EXISTS incidents_number_seq START 1;


CREATE OR REPLACE FUNCTION set_incident_number()
RETURNS TRIGGER AS $$
BEGIN
  IF NEW.number IS NULL OR NEW.number = '' THEN
    NEW.number := 'INC' || LPAD(nextval('incidents_number_seq')::text, 7, '0');
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;
DROP TRIGGER IF EXISTS trg_set_incident_number ON public.incidents;

CREATE TRIGGER trg_set_incident_number
BEFORE INSERT ON public.incidents
FOR EACH ROW
EXECUTE FUNCTION set_incident_number();
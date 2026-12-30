-- Planned workouts only (category WORKOUT); notes and other calendar entries are dropped.
-- Plus home sessions that are loaded on the watch by USB and so are not on the
-- intervals.icu calendar (seed home_sessions). Their ids are negative so they can't
-- clash with intervals.icu event ids.
select
    event_id,
    event_date,
    event_type,
    {{ sport_family('event_type') }} as sport_family,
    name as event_name,
    planned_secs / 60.0 as planned_min,
    (raw_json ->> 'icu_training_load')::numeric as planned_load,
    paired_activity_id,
    external_id,
    pulled_at
from {{ source('staging', 'intervals_events_raw') }}
where category = 'WORKOUT'

union all

select
    -session_id::bigint,
    session_date::date,
    event_type,
    {{ sport_family('event_type') }},
    session_name,
    planned_min::numeric,
    null::numeric,
    null,
    'home-' || session_id,
    null
from {{ ref('home_sessions') }}

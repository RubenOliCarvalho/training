-- One row per activity with the session it belongs to. A device stopped mid-session
-- leaves several recordings; consecutive activities of the same sport family whose gap
-- (previous end = start + elapsed time, to the next start) is <= 10 minutes form one
-- session. session_id = activity_id of the session's first recording.
-- Different sports never merge (ride then run = 2 sessions); a real double day
-- (gap of hours) stays 2 sessions.

with activities as (

    select
        activity_id,
        start_date_local,
        start_date_local + elapsed_time_min * interval '1 minute' as end_date_local,
        coalesce(sport_family, activity_type) as sport_family
    from {{ ref('stg_intervals_activities') }}

),

flagged as (

    select
        *,
        case
            when lag(end_date_local) over w is not null
             and start_date_local - lag(end_date_local) over w <= interval '10 minutes'
            then 0 else 1
        end as is_session_start
    from activities
    window w as (partition by sport_family order by start_date_local, activity_id)

),

numbered as (

    select
        *,
        sum(is_session_start) over (
            partition by sport_family order by start_date_local, activity_id
        ) as session_seq
    from flagged

)

select
    activity_id,
    first_value(activity_id) over (
        partition by sport_family, session_seq order by start_date_local, activity_id
    ) as session_id,
    count(*) over (partition by sport_family, session_seq) as session_pieces
from numbered

-- One row per planned workout with the activity that fulfilled it, if any.
--
-- Matching: intervals.icu's own pairing (paired_activity_id) first. It misses
-- sessions whose recorded type differs from the plan (planned "Run", recorded
-- "TrailRun"), so unpaired workouts fall back to an unpaired activity of the
-- same sport family on the same day, closest in duration to the plan.
-- A session recorded in several pieces (device stopped mid-session) counts as one:
-- any other unmatched activity of the same sport family on the same day is added
-- to the matched one (minutes summed, HR/power time-weighted, max HR = max).
-- activity_id stays the main (matched) activity; activity_ids lists all pieces.
-- Status is relative to the day the models were built (current_date).

with events as (

    select * from {{ ref('stg_intervals_events') }}

),

activities as (

    select
        activity_id,
        start_date_local::date as activity_date,
        sport_family,
        activity_name,
        moving_time_min,
        avg_heartrate,
        max_heartrate,
        avg_watts,
        ftp_at_activity,
        paired_event_id
    from {{ ref('stg_intervals_activities') }}

),

-- Minutes above the easy cap = HR Z3 and up, using the zones intervals.icu applied to
-- that activity (above 140 bpm until 25 Nov 2026, above 148 after the zone update).
hr_over_cap as (

    select
        activity_id,
        sum(secs) filter (where zone in ('Z3', 'Z4', 'Z5', 'Z6', 'Z7')) / 60.0 as mins_over_hr_cap
    from {{ ref('int_activity_zone_times') }}
    where zone_type = 'hr'
    group by 1

),

-- Minutes above the easy power limit = power Z3 and up (above 75% of the FTP set at the
-- time). SS overlaps Z3/Z4 and is left out. Null, not 0, when no power was recorded.
power_over_cap as (

    select
        activity_id,
        case when sum(secs) filter (where zone <> 'SS') > 0 then
            coalesce(sum(secs) filter (where zone in ('Z3', 'Z4', 'Z5', 'Z6', 'Z7')), 0) / 60.0
        end as mins_over_power_cap
    from {{ ref('int_activity_zone_times') }}
    where zone_type = 'power'
    group by 1

),

paired_by_icu as (

    select e.event_id, a.activity_id
    from events e
    join activities a on a.activity_id = e.paired_activity_id

),

fallback as (

    select e.event_id, m.activity_id
    from events e
    cross join lateral (
        select a.activity_id
        from activities a
        where a.activity_date = e.event_date
          and a.sport_family = e.sport_family
          and a.activity_id not in (select activity_id from paired_by_icu)
          and (a.paired_event_id is null or a.paired_event_id = e.event_id)
        order by abs(a.moving_time_min - coalesce(e.planned_min, a.moving_time_min))
        limit 1
    ) m
    where e.event_id not in (select event_id from paired_by_icu)

),

matched as (

    select event_id, activity_id, 'intervals.icu' as matched_by from paired_by_icu
    union all
    select event_id, activity_id, 'same day and sport' as matched_by from fallback

),

-- Extra pieces: unmatched, same day and sport family as a done event, not paired by
-- intervals.icu to another event. If two such events share a day, the piece goes to
-- the lowest event_id so it is never counted twice.
extra_pieces as (

    select distinct on (a.activity_id) e.event_id, a.activity_id
    from matched m
    join events e on e.event_id = m.event_id
    join activities a
      on a.activity_date = e.event_date
     and a.sport_family = e.sport_family
    where a.activity_id not in (select activity_id from matched)
      and (a.paired_event_id is null or a.paired_event_id = e.event_id)
    order by a.activity_id, e.event_id

),

pieces as (

    select event_id, activity_id from matched
    union all
    select event_id, activity_id from extra_pieces

),

session_totals as (

    select
        p.event_id,
        array_agg(p.activity_id order by a.moving_time_min desc) as activity_ids,
        sum(a.moving_time_min) as moving_time_min,
        sum(a.avg_heartrate * a.moving_time_min) filter (where a.avg_heartrate is not null)
            / nullif(sum(a.moving_time_min) filter (where a.avg_heartrate is not null), 0) as avg_heartrate,
        max(a.max_heartrate) as max_heartrate,
        sum(a.avg_watts * a.moving_time_min) filter (where a.avg_watts is not null)
            / nullif(sum(a.moving_time_min) filter (where a.avg_watts is not null), 0) as avg_watts,
        sum(h.mins_over_hr_cap) as mins_over_hr_cap,
        sum(w.mins_over_power_cap) as mins_over_power_cap
    from pieces p
    join activities a on a.activity_id = p.activity_id
    left join hr_over_cap h on h.activity_id = p.activity_id
    left join power_over_cap w on w.activity_id = p.activity_id
    group by 1

)

select
    e.event_id,
    e.event_date,
    date_trunc('week', e.event_date)::date as week_start,
    e.sport_family,
    e.event_type,
    e.event_name,
    round(e.planned_min, 1) as planned_min,
    case
        when m.activity_id is not null then 'done'
        when e.event_date > current_date then 'upcoming'
        when e.event_date = current_date then 'today'
        else 'missed'
    end as status,
    m.activity_id,
    m.matched_by,
    a.activity_name,
    round(t.moving_time_min, 1) as actual_min,
    round(100 * t.moving_time_min / nullif(e.planned_min, 0)) as duration_pct,
    round(t.avg_heartrate) as avg_heartrate,
    t.max_heartrate,
    round(t.avg_watts) as avg_watts,
    round(t.mins_over_hr_cap, 1) as mins_over_hr_cap,
    -- Easy sessions only; tests and harder sets are exempt. Runs and walks are judged on HR (top of
    -- Z2: 148 bpm since 25 Nov 2026, 140 before), rides on power (since 30 Dec 2026).
    x.is_easy and e.sport_family not in ('Ride', 'WeightTraining') as hr_cap_applies,
    t.activity_ids,
    round(t.mins_over_power_cap, 1) as mins_over_power_cap,
    x.is_easy and e.sport_family = 'Ride' as power_cap_applies,
    case when e.sport_family = 'Ride' then round(0.75 * a.ftp_at_activity) end as power_cap_w
from events e
left join matched m on m.event_id = e.event_id
left join activities a on a.activity_id = m.activity_id
left join session_totals t on t.event_id = e.event_id
cross join lateral (
    select not (e.event_name ilike any (array[
        '%ramp test%', '%tempo%', '%steadystate%', '%force%', '%hill%', '%interval%'
    ])) as is_easy
) x
order by e.event_date, e.event_id

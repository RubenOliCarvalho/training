-- Projected Fitness/Fatigue/Form from tomorrow to the last planned workout on the calendar.
-- It stops there on purpose: with nothing planned yet, a longer line would only show decay.
--
-- Same recursion as intervals.icu (42- and 7-day exponential averages of daily load;
-- its own projection was reproduced to 3 decimals on 21 Dec 2026). The planned loads differ:
--   * rides: intervals.icu's planned load (from % FTP; close to what is actually recorded)
--   * other sports: planned minutes x own load per planned minute over the last 28 days,
--     else load per minute of all activities of that sport in the last 365 days.
--     intervals.icu's planned load for HR-based runs is ~1/3 of the recorded load, and
--     missing for walks.
with recursive events as (

    select event_id, event_date, sport_family, planned_min, planned_load
    from {{ ref('stg_intervals_events') }}

),

planned as (

    select e.*, s.status, s.activity_ids
    from events e
    join {{ ref('mart_planned_sessions') }} s on s.event_id = e.event_id

),

session_rate as (

    select p.sport_family, sum(a.training_load) / nullif(sum(p.planned_min), 0) as load_per_min
    from planned p
    cross join lateral (
        select sum(training_load) as training_load
        from {{ ref('stg_intervals_activities') }}
        where activity_id = any(p.activity_ids)
    ) a
    where p.status = 'done'
      and p.event_date >= current_date - 28
      and a.training_load is not null
    group by 1

),

activity_rate as (

    select sport_family, sum(training_load) / nullif(sum(moving_time_min), 0) as load_per_min
    from {{ ref('stg_intervals_activities') }}
    where start_date_local::date >= current_date - 365
      and training_load is not null
    group by 1

),

-- Sessions still to do: today's if not recorded yet, and everything after.
remaining as (

    select
        p.event_date,
        sum(coalesce(
            case when p.sport_family = 'Ride' then p.planned_load end,
            p.planned_min * coalesce(s.load_per_min, a.load_per_min),
            p.planned_load,
            0
        )) as expected_load
    from planned p
    left join session_rate s on s.sport_family = p.sport_family
    left join activity_rate a on a.sport_family = p.sport_family
    where p.status in ('today', 'upcoming')
    group by 1

),

-- intervals.icu adds the load of a planned workout to today's ctl/atl until it is paired
-- with an activity, so today's (sometimes yesterday's) values can be too high. Start from
-- the latest day before today whose load equals the recorded activities and replay from there.
anchor as (

    select d.calendar_date, d.ctl, d.atl
    from {{ ref('int_training_load_daily') }} d
    left join {{ ref('stg_intervals_wellness') }} w on w.wellness_date = d.calendar_date
    where d.calendar_date between current_date - 7 and current_date - 1
      and d.ctl is not null
      and d.atl is not null
    order by (abs(coalesce(w.ctl_load, 0) - d.daily_training_load) < 0.5) desc, d.calendar_date desc
    limit 1

),

days as (

    select
        g::date as projection_date,
        (coalesce(d.daily_training_load, 0) + coalesce(r.expected_load, 0))::double precision as day_load
    from anchor
    cross join generate_series(
        anchor.calendar_date + 1, (select max(event_date) from remaining), interval '1 day'
    ) g
    left join {{ ref('int_training_load_daily') }} d on d.calendar_date = g::date
    left join remaining r on r.event_date = g::date

),

projected as (

    select
        calendar_date as projection_date,
        0::double precision as day_load,
        ctl::double precision as ctl,
        atl::double precision as atl
    from anchor

    union all

    select
        d.projection_date,
        d.day_load,
        p.ctl * exp(-1 / 42.0::double precision) + d.day_load * (1 - exp(-1 / 42.0::double precision)),
        p.atl * exp(-1 / 7.0::double precision) + d.day_load * (1 - exp(-1 / 7.0::double precision))
    from projected p
    join days d on d.projection_date = p.projection_date + 1

)

select
    projection_date,
    round(day_load::numeric, 1) as planned_load,
    ctl,
    atl,
    ctl - atl as tsb
from projected
where projection_date > current_date
order by projection_date

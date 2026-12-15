-- Problem B - Quote & Buy.
--
-- One quote per application. The answers are stored as given, next to the
-- outcome the rules produced, so a price can always be re-explained later.
--
--   NEW -> QUOTED   -> BOUND                (auto-quoted, customer buys)
--   NEW -> REFERRED -> OFFERED -> BOUND     (underwriter counters, customer accepts)
--                   -> DECLINED
--
-- Nothing is ever bought without a valid offer on the row, and the server
-- checks that - a hidden button is not a rule.

create table if not exists quote (
    id              integer primary key autoincrement,
    created_at      text    not null,

    -- the questionnaire, exactly as submitted
    building_type   text    not null,
    staff_count     integer not null,
    has_fryer       integer not null,
    annual_revenue  real    not null,

    status          text    not null default 'NEW',

    -- what the rules decided
    rule_version    text    not null,
    quoted_price    real,              -- null when referred
    factors         text,              -- JSON breakdown: "why this price?"
    referral_reasons text,             -- JSON list, null when auto-quoted

    -- what a human decided, if anyone had to
    decided_at      text,
    decided_by      text,
    final_price     real,              -- the underwriter's price, if they countered
    note            text,

    bought_at       text
);

create index if not exists idx_quote_status on quote (status);

-- Every change, appended, never edited. This is the answer to "how do we know
-- what happened to this application?".
create table if not exists quote_event (
    id          integer primary key autoincrement,
    quote_id    integer not null references quote (id),
    at          text    not null,
    kind        text    not null,
    actor       text    not null,
    detail      text
);

create index if not exists idx_event_quote on quote_event (quote_id, id);

-- The original quick demo remains readable. A full questionnaire has a
-- separate immutable assessment so older records need no fabricated fields.
create table if not exists tariff_case (
    quote_id   integer primary key references quote (id),
    answers    text not null,
    assessment text not null,
    decision   text
);

create table if not exists owner_account (
    token text primary key,
    name text not null,
    contact text not null
);
create table if not exists owner_alert (
    quote_id integer primary key references quote(id) on delete cascade,
    token text not null references owner_account(token),
    message text,
    delivery text not null default 'waiting'
);

create table if not exists registration_key (
    quote_id integer primary key references quote(id) on delete cascade,
    digest text not null
);

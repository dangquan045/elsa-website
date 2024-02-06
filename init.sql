--
-- PostgreSQL database dump
--

-- Dumped from database version 14.1 (Debian 14.1-1.pgdg110+1)
-- Dumped by pg_dump version 14.1 (Debian 14.1-1.pgdg110+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: api_accesstradecpqlmodel; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_accesstradecpqlmodel (
    id integer NOT NULL,
    crm_lead_id character varying(200) NOT NULL,
    accesstrade_conversion_id character varying(200),
    data jsonb,
    update_history jsonb,
    qualified integer NOT NULL,
    re_checked integer NOT NULL,
    close integer NOT NULL,
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.api_accesstradecpqlmodel OWNER TO postgres;

--
-- Name: api_accesstradecpqlmodel_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_accesstradecpqlmodel_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_accesstradecpqlmodel_id_seq OWNER TO postgres;

--
-- Name: api_accesstradecpqlmodel_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_accesstradecpqlmodel_id_seq OWNED BY public.api_accesstradecpqlmodel.id;


--
-- Name: api_accesstradecpqlmodelhistory; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_accesstradecpqlmodelhistory (
    id integer NOT NULL,
    crm_lead_id character varying(200) NOT NULL,
    accesstrade_conversion_id character varying(200),
    data jsonb,
    update_history jsonb,
    qualified integer NOT NULL,
    re_checked integer NOT NULL,
    close integer NOT NULL,
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.api_accesstradecpqlmodelhistory OWNER TO postgres;

--
-- Name: api_accesstradecpqlmodelhistory_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_accesstradecpqlmodelhistory_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_accesstradecpqlmodelhistory_id_seq OWNER TO postgres;

--
-- Name: api_accesstradecpqlmodelhistory_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_accesstradecpqlmodelhistory_id_seq OWNED BY public.api_accesstradecpqlmodelhistory.id;


--
-- Name: api_affiliatetracking; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_affiliatetracking (
    id integer NOT NULL,
    function character varying(60) NOT NULL,
    args character varying(1000) NOT NULL,
    kwargs character varying(1000) NOT NULL,
    flag boolean NOT NULL,
    reason character varying(100) NOT NULL,
    crm_id character varying(100),
    tracking character varying(100),
    created timestamp with time zone NOT NULL,
    last_modified timestamp with time zone NOT NULL
);


ALTER TABLE public.api_affiliatetracking OWNER TO postgres;

--
-- Name: api_affiliatetracking_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_affiliatetracking_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_affiliatetracking_id_seq OWNER TO postgres;

--
-- Name: api_affiliatetracking_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_affiliatetracking_id_seq OWNED BY public.api_affiliatetracking.id;


--
-- Name: api_assessmenttestaction; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_assessmenttestaction (
    id integer NOT NULL,
    client_id character varying(36) NOT NULL,
    test_id character varying(36),
    sentence_id character varying(36),
    sentence character varying(360),
    score numeric(10,2) NOT NULL,
    score_detail jsonb,
    action character varying(10),
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.api_assessmenttestaction OWNER TO postgres;

--
-- Name: api_assessmenttestaction_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_assessmenttestaction_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_assessmenttestaction_id_seq OWNER TO postgres;

--
-- Name: api_assessmenttestaction_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_assessmenttestaction_id_seq OWNED BY public.api_assessmenttestaction.id;


--
-- Name: api_assessmenttestuser; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_assessmenttestuser (
    id integer NOT NULL,
    client_id character varying(36) NOT NULL,
    cookie_id character varying(36),
    elsa_id character varying(36),
    crm_id character varying(36),
    user_agent character varying(300),
    user_info jsonb,
    campaign_info jsonb,
    payment_info jsonb,
    extra_info jsonb,
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.api_assessmenttestuser OWNER TO postgres;

--
-- Name: api_assessmenttestuser_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_assessmenttestuser_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_assessmenttestuser_id_seq OWNER TO postgres;

--
-- Name: api_assessmenttestuser_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_assessmenttestuser_id_seq OWNED BY public.api_assessmenttestuser.id;


--
-- Name: api_campaignactiontype; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_campaignactiontype (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    action_name character varying(256) NOT NULL,
    entry_number integer NOT NULL,
    camp_email_reg_id integer NOT NULL
);


ALTER TABLE public.api_campaignactiontype OWNER TO postgres;

--
-- Name: api_campaignactiontype_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_campaignactiontype_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_campaignactiontype_id_seq OWNER TO postgres;

--
-- Name: api_campaignactiontype_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_campaignactiontype_id_seq OWNED BY public.api_campaignactiontype.id;


--
-- Name: api_campaignentryids; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_campaignentryids (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    entry_id character varying(100) NOT NULL,
    camp_email_reg_id integer NOT NULL
);


ALTER TABLE public.api_campaignentryids OWNER TO postgres;

--
-- Name: api_campaignentryids_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_campaignentryids_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_campaignentryids_id_seq OWNER TO postgres;

--
-- Name: api_campaignentryids_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_campaignentryids_id_seq OWNED BY public.api_campaignentryids.id;


--
-- Name: api_campaignk12entryids; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_campaignk12entryids (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    deal_email character varying(100),
    deal_name character varying(100),
    entry_id character varying(100) NOT NULL,
    camp_email_reg_id integer,
    order_entry integer NOT NULL
);


ALTER TABLE public.api_campaignk12entryids OWNER TO postgres;

--
-- Name: api_campaignk12entryids_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_campaignk12entryids_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_campaignk12entryids_id_seq OWNER TO postgres;

--
-- Name: api_campaignk12entryids_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_campaignk12entryids_id_seq OWNED BY public.api_campaignk12entryids.id;


--
-- Name: api_campaignk12registration; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_campaignk12registration (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    campaign_code character varying(100) NOT NULL,
    email character varying(100) NOT NULL,
    referrals_count integer NOT NULL,
    invite_id character varying(160) NOT NULL,
    lang character varying(6) NOT NULL,
    deal_name character varying(100)
);


ALTER TABLE public.api_campaignk12registration OWNER TO postgres;

--
-- Name: api_campaignk12registration_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_campaignk12registration_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_campaignk12registration_id_seq OWNER TO postgres;

--
-- Name: api_campaignk12registration_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_campaignk12registration_id_seq OWNED BY public.api_campaignk12registration.id;


--
-- Name: api_campaignregistration; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_campaignregistration (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    campaign_code character varying(100) NOT NULL,
    email character varying(100) NOT NULL,
    invite_number integer NOT NULL,
    invite_link character varying(160),
    "order" integer NOT NULL,
    lang character varying(6) NOT NULL
);


ALTER TABLE public.api_campaignregistration OWNER TO postgres;

--
-- Name: api_campaignregistration_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_campaignregistration_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_campaignregistration_id_seq OWNER TO postgres;

--
-- Name: api_campaignregistration_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_campaignregistration_id_seq OWNED BY public.api_campaignregistration.id;


--
-- Name: api_chatbotlead; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_chatbotlead (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    phone character varying(30),
    lead_id character varying(30) NOT NULL,
    messenger_user_id character varying(60) NOT NULL,
    email character varying(200),
    name character varying(100)
);


ALTER TABLE public.api_chatbotlead OWNER TO postgres;

--
-- Name: api_chatbotlead_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_chatbotlead_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_chatbotlead_id_seq OWNER TO postgres;

--
-- Name: api_chatbotlead_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_chatbotlead_id_seq OWNED BY public.api_chatbotlead.id;


--
-- Name: api_codid; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_codid (
    id character varying(36) NOT NULL,
    voucher_code character varying(200),
    phone character varying(24)
);


ALTER TABLE public.api_codid OWNER TO postgres;

--
-- Name: api_couponcodefpt; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_couponcodefpt (
    id integer NOT NULL,
    serial character varying(60) NOT NULL,
    code character varying(60) NOT NULL,
    expired_date timestamp with time zone NOT NULL,
    type_code character varying(10),
    flag boolean NOT NULL
);


ALTER TABLE public.api_couponcodefpt OWNER TO postgres;

--
-- Name: api_couponcodefpt_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_couponcodefpt_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_couponcodefpt_id_seq OWNER TO postgres;

--
-- Name: api_couponcodefpt_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_couponcodefpt_id_seq OWNED BY public.api_couponcodefpt.id;


--
-- Name: api_dbgsheet; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_dbgsheet (
    id integer NOT NULL,
    sheet_name character varying(200) NOT NULL,
    "row" jsonb,
    email character varying(100),
    created timestamp with time zone NOT NULL,
    last_modified timestamp with time zone NOT NULL,
    flag boolean
);


ALTER TABLE public.api_dbgsheet OWNER TO postgres;

--
-- Name: api_dbgsheet_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_dbgsheet_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_dbgsheet_id_seq OWNER TO postgres;

--
-- Name: api_dbgsheet_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_dbgsheet_id_seq OWNED BY public.api_dbgsheet.id;


--
-- Name: api_externalvouchertracking; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_externalvouchertracking (
    id integer NOT NULL,
    function character varying(60) NOT NULL,
    args character varying(1000) NOT NULL,
    kwargs character varying(1000) NOT NULL,
    flag boolean NOT NULL,
    reason character varying(100) NOT NULL,
    provider character varying(100),
    created timestamp with time zone NOT NULL,
    last_modified timestamp with time zone NOT NULL
);


ALTER TABLE public.api_externalvouchertracking OWNER TO postgres;

--
-- Name: api_externalvouchertracking_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_externalvouchertracking_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_externalvouchertracking_id_seq OWNER TO postgres;

--
-- Name: api_externalvouchertracking_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_externalvouchertracking_id_seq OWNED BY public.api_externalvouchertracking.id;


--
-- Name: api_freevoucher; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_freevoucher (
    sms_code character varying(16) NOT NULL,
    phone character varying(20) NOT NULL,
    email character varying(200),
    name character varying(200),
    voucher character varying(200),
    quantity integer,
    submit_form text,
    image text,
    expire timestamp with time zone NOT NULL,
    created timestamp with time zone NOT NULL,
    last_modified timestamp with time zone NOT NULL,
    sms_number character varying(8),
    country character varying(20),
    utm_source character varying(200),
    json_data jsonb
);


ALTER TABLE public.api_freevoucher OWNER TO postgres;

--
-- Name: api_freevoucherall; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_freevoucherall (
    sms_code character varying(16) NOT NULL,
    phone character varying(20) NOT NULL,
    email character varying(200),
    name character varying(200),
    voucher character varying(200),
    quantity integer,
    submit_form text,
    image text,
    expire timestamp with time zone NOT NULL,
    created timestamp with time zone NOT NULL,
    last_modified timestamp with time zone NOT NULL,
    sms_number character varying(8),
    country character varying(20),
    utm_source character varying(200),
    json_data jsonb
);


ALTER TABLE public.api_freevoucherall OWNER TO postgres;

--
-- Name: api_freevoucheriplimit; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_freevoucheriplimit (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    ip character varying(30) NOT NULL,
    discount_code character varying(30) NOT NULL,
    membership character varying(30) NOT NULL,
    voucher character varying(60) NOT NULL
);


ALTER TABLE public.api_freevoucheriplimit OWNER TO postgres;

--
-- Name: api_freevoucheriplimit_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_freevoucheriplimit_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_freevoucheriplimit_id_seq OWNER TO postgres;

--
-- Name: api_freevoucheriplimit_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_freevoucheriplimit_id_seq OWNED BY public.api_freevoucheriplimit.id;


--
-- Name: api_freevoucherphonelimit; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_freevoucherphonelimit (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    phone character varying(30) NOT NULL,
    campaign character varying(30) NOT NULL,
    membership character varying(100) NOT NULL,
    sms_number character varying(8) NOT NULL,
    voucher character varying(60)
);


ALTER TABLE public.api_freevoucherphonelimit OWNER TO postgres;

--
-- Name: api_freevoucherphonelimit_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_freevoucherphonelimit_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_freevoucherphonelimit_id_seq OWNER TO postgres;

--
-- Name: api_freevoucherphonelimit_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_freevoucherphonelimit_id_seq OWNED BY public.api_freevoucherphonelimit.id;


--
-- Name: api_fundiinorder; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_fundiinorder (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    order_id character varying(100) NOT NULL,
    crm_id character varying(100) NOT NULL,
    type character varying(10) NOT NULL,
    name character varying(100) NOT NULL,
    email character varying(160) NOT NULL,
    phone character varying(20) NOT NULL,
    voucher character varying(300),
    membership character varying(300) NOT NULL,
    discount_code character varying(100) NOT NULL,
    lead_source character varying(160),
    second_discount_code character varying(100),
    price double precision NOT NULL,
    tag character varying(100),
    payment_status integer NOT NULL,
    payment_status_meaning character varying(100)
);


ALTER TABLE public.api_fundiinorder OWNER TO postgres;

--
-- Name: api_fundiinorder_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_fundiinorder_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_fundiinorder_id_seq OWNER TO postgres;

--
-- Name: api_fundiinorder_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_fundiinorder_id_seq OWNED BY public.api_fundiinorder.id;


--
-- Name: api_gsheet; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_gsheet (
    id integer NOT NULL,
    function character varying(60) NOT NULL,
    args character varying(1000) NOT NULL,
    kwargs character varying(1000) NOT NULL,
    flag boolean NOT NULL,
    reason character varying(100) NOT NULL,
    created timestamp with time zone NOT NULL,
    last_modified timestamp with time zone NOT NULL,
    email character varying(100)
);


ALTER TABLE public.api_gsheet OWNER TO postgres;

--
-- Name: api_gsheet_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_gsheet_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_gsheet_id_seq OWNER TO postgres;

--
-- Name: api_gsheet_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_gsheet_id_seq OWNED BY public.api_gsheet.id;


--
-- Name: api_htmlcachekeys; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_htmlcachekeys (
    id integer NOT NULL,
    path character varying(100) NOT NULL,
    key character varying(200) NOT NULL
);


ALTER TABLE public.api_htmlcachekeys OWNER TO postgres;

--
-- Name: api_htmlcachekeys_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_htmlcachekeys_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_htmlcachekeys_id_seq OWNER TO postgres;

--
-- Name: api_htmlcachekeys_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_htmlcachekeys_id_seq OWNED BY public.api_htmlcachekeys.id;


--
-- Name: api_hubspotform; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_hubspotform (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    submitted_at timestamp with time zone NOT NULL,
    page_url character varying(255),
    form_guid character varying(36) NOT NULL,
    email character varying(100) NOT NULL,
    contact_id integer,
    is_deal boolean NOT NULL,
    is_write boolean NOT NULL
);


ALTER TABLE public.api_hubspotform OWNER TO postgres;

--
-- Name: api_hubspotform_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_hubspotform_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_hubspotform_id_seq OWNER TO postgres;

--
-- Name: api_hubspotform_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_hubspotform_id_seq OWNED BY public.api_hubspotform.id;


--
-- Name: api_hubspotjob; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_hubspotjob (
    id integer NOT NULL,
    action_args jsonb NOT NULL,
    action_flag smallint NOT NULL,
    action_time timestamp with time zone NOT NULL,
    finished boolean NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL
);


ALTER TABLE public.api_hubspotjob OWNER TO postgres;

--
-- Name: api_hubspotjob_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_hubspotjob_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_hubspotjob_id_seq OWNER TO postgres;

--
-- Name: api_hubspotjob_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_hubspotjob_id_seq OWNED BY public.api_hubspotjob.id;


--
-- Name: api_lcdistrictmodel; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_lcdistrictmodel (
    id integer NOT NULL,
    country_code character varying(2) NOT NULL,
    province_id integer,
    district_name character varying(200),
    district_name_local character varying(200),
    district_name_convert character varying(200),
    active integer
);


ALTER TABLE public.api_lcdistrictmodel OWNER TO postgres;

--
-- Name: api_lcdistrictmodel_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_lcdistrictmodel_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_lcdistrictmodel_id_seq OWNER TO postgres;

--
-- Name: api_lcdistrictmodel_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_lcdistrictmodel_id_seq OWNED BY public.api_lcdistrictmodel.id;


--
-- Name: api_lcprovincemodel; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_lcprovincemodel (
    id integer NOT NULL,
    country_code character varying(2) NOT NULL,
    code character varying(5),
    province_name character varying(200),
    province_name_local character varying(200),
    province_name_convert character varying(200),
    active integer
);


ALTER TABLE public.api_lcprovincemodel OWNER TO postgres;

--
-- Name: api_lcprovincemodel_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_lcprovincemodel_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_lcprovincemodel_id_seq OWNER TO postgres;

--
-- Name: api_lcprovincemodel_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_lcprovincemodel_id_seq OWNED BY public.api_lcprovincemodel.id;


--
-- Name: api_lcwardmodel; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_lcwardmodel (
    id integer NOT NULL,
    country_code character varying(2) NOT NULL,
    commune_name character varying(200),
    commune_name_local character varying(200),
    commune_name_convert character varying(200),
    district_id integer,
    province_id integer,
    active integer
);


ALTER TABLE public.api_lcwardmodel OWNER TO postgres;

--
-- Name: api_lcwardmodel_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_lcwardmodel_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_lcwardmodel_id_seq OWNER TO postgres;

--
-- Name: api_lcwardmodel_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_lcwardmodel_id_seq OWNED BY public.api_lcwardmodel.id;


--
-- Name: api_mojopayment; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_mojopayment (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    transaction_id character varying(100) NOT NULL,
    issue character varying(100),
    handled boolean NOT NULL,
    voucher character varying(100)
);


ALTER TABLE public.api_mojopayment OWNER TO postgres;

--
-- Name: api_mojopayment_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_mojopayment_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_mojopayment_id_seq OWNER TO postgres;

--
-- Name: api_mojopayment_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_mojopayment_id_seq OWNED BY public.api_mojopayment.id;


--
-- Name: api_ordervat; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_ordervat (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    crm_id character varying(160) NOT NULL,
    number character varying(100) NOT NULL,
    company character varying(160) NOT NULL,
    name character varying(160),
    address character varying(255) NOT NULL,
    email character varying(160) NOT NULL,
    is_tracked boolean NOT NULL
);


ALTER TABLE public.api_ordervat OWNER TO postgres;

--
-- Name: api_ordervat_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_ordervat_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_ordervat_id_seq OWNER TO postgres;

--
-- Name: api_ordervat_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_ordervat_id_seq OWNED BY public.api_ordervat.id;


--
-- Name: api_paypalb2border; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_paypalb2border (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    order_id character varying(100) NOT NULL,
    discount_code character varying(100) NOT NULL,
    currency character varying(10) NOT NULL,
    price numeric(10,2) NOT NULL,
    status character varying(20) NOT NULL,
    transaction_id character varying(100)
);


ALTER TABLE public.api_paypalb2border OWNER TO postgres;

--
-- Name: api_paypalb2border_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_paypalb2border_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_paypalb2border_id_seq OWNER TO postgres;

--
-- Name: api_paypalb2border_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_paypalb2border_id_seq OWNED BY public.api_paypalb2border.id;


--
-- Name: api_paypalpayment; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_paypalpayment (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    transaction_id character varying(100) NOT NULL,
    issue character varying(100),
    handled boolean NOT NULL,
    voucher character varying(100)
);


ALTER TABLE public.api_paypalpayment OWNER TO postgres;

--
-- Name: api_paypalpayment_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_paypalpayment_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_paypalpayment_id_seq OWNER TO postgres;

--
-- Name: api_paypalpayment_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_paypalpayment_id_seq OWNED BY public.api_paypalpayment.id;


--
-- Name: api_paypalpending; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_paypalpending (
    id integer NOT NULL,
    url character varying(500),
    email character varying(160),
    tx character varying(160) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.api_paypalpending OWNER TO postgres;

--
-- Name: api_paypalpending_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_paypalpending_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_paypalpending_id_seq OWNER TO postgres;

--
-- Name: api_paypalpending_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_paypalpending_id_seq OWNED BY public.api_paypalpending.id;


--
-- Name: api_paypalunverified; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_paypalunverified (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    url character varying(500) NOT NULL,
    email character varying(160),
    tx character varying(160) NOT NULL,
    "check" boolean NOT NULL,
    "real" boolean NOT NULL
);


ALTER TABLE public.api_paypalunverified OWNER TO postgres;

--
-- Name: api_paypalunverified_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_paypalunverified_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_paypalunverified_id_seq OWNER TO postgres;

--
-- Name: api_paypalunverified_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_paypalunverified_id_seq OWNED BY public.api_paypalunverified.id;


--
-- Name: api_quantityorder; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_quantityorder (
    id integer NOT NULL,
    order_id character varying(160) NOT NULL,
    crm_ids text,
    bundle text,
    register_info jsonb,
    cod_info jsonb,
    payment_info jsonb,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.api_quantityorder OWNER TO postgres;

--
-- Name: api_quantityorder_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_quantityorder_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_quantityorder_id_seq OWNER TO postgres;

--
-- Name: api_quantityorder_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_quantityorder_id_seq OWNED BY public.api_quantityorder.id;


--
-- Name: api_raffle; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_raffle (
    id integer NOT NULL,
    email character varying(60) NOT NULL
);


ALTER TABLE public.api_raffle OWNER TO postgres;

--
-- Name: api_raffle_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_raffle_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_raffle_id_seq OWNER TO postgres;

--
-- Name: api_raffle_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_raffle_id_seq OWNED BY public.api_raffle.id;


--
-- Name: api_referral; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_referral (
    id integer NOT NULL,
    user_id character varying(100) NOT NULL,
    referral_id character varying(160) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.api_referral OWNER TO postgres;

--
-- Name: api_referral_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_referral_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_referral_id_seq OWNER TO postgres;

--
-- Name: api_referral_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_referral_id_seq OWNED BY public.api_referral.id;


--
-- Name: api_referralpayment; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_referralpayment (
    id integer NOT NULL,
    crm_id character varying(160) NOT NULL,
    referral_id character varying(160) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.api_referralpayment OWNER TO postgres;

--
-- Name: api_referralpayment_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_referralpayment_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_referralpayment_id_seq OWNER TO postgres;

--
-- Name: api_referralpayment_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_referralpayment_id_seq OWNED BY public.api_referralpayment.id;


--
-- Name: api_subscription; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_subscription (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    order_id character varying(100),
    crm_id character varying(160) NOT NULL,
    voucher_code character varying(200),
    email character varying(200),
    reason text,
    is_success boolean NOT NULL,
    membership character varying(80),
    tx character varying(100)
);


ALTER TABLE public.api_subscription OWNER TO postgres;

--
-- Name: api_subscription_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_subscription_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_subscription_id_seq OWNER TO postgres;

--
-- Name: api_subscription_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_subscription_id_seq OWNED BY public.api_subscription.id;


--
-- Name: api_successpayment; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_successpayment (
    id integer NOT NULL,
    crm_id character varying(160) NOT NULL,
    lead_source character varying(160),
    method character varying(20),
    tracking_id character varying(60),
    user_info jsonb,
    payment_info jsonb,
    discount_info jsonb,
    campaign_info jsonb,
    extra_info jsonb,
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.api_successpayment OWNER TO postgres;

--
-- Name: api_successpayment_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_successpayment_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_successpayment_id_seq OWNER TO postgres;

--
-- Name: api_successpayment_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_successpayment_id_seq OWNED BY public.api_successpayment.id;


--
-- Name: api_testmodel; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_testmodel (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.api_testmodel OWNER TO postgres;

--
-- Name: api_testmodel_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_testmodel_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_testmodel_id_seq OWNER TO postgres;

--
-- Name: api_testmodel_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_testmodel_id_seq OWNED BY public.api_testmodel.id;


--
-- Name: api_trackingleadsource; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_trackingleadsource (
    id integer NOT NULL,
    crm_id character varying(160) NOT NULL,
    web_tracking_lead_source text NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.api_trackingleadsource OWNER TO postgres;

--
-- Name: api_trackingleadsource_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_trackingleadsource_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_trackingleadsource_id_seq OWNER TO postgres;

--
-- Name: api_trackingleadsource_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_trackingleadsource_id_seq OWNED BY public.api_trackingleadsource.id;


--
-- Name: api_vipwaitinglist; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_vipwaitinglist (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    email character varying(100) NOT NULL,
    invite_number integer NOT NULL,
    invite_id character varying(160) NOT NULL,
    invite_link character varying(160),
    lang character varying(6) NOT NULL,
    "order" integer NOT NULL
);


ALTER TABLE public.api_vipwaitinglist OWNER TO postgres;

--
-- Name: api_vipwaitinglist_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_vipwaitinglist_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_vipwaitinglist_id_seq OWNER TO postgres;

--
-- Name: api_vipwaitinglist_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_vipwaitinglist_id_seq OWNED BY public.api_vipwaitinglist.id;


--
-- Name: api_voucher; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_voucher (
    id integer NOT NULL,
    voucher_type character varying(50) NOT NULL,
    voucher character varying(30) NOT NULL,
    membership character varying(30) NOT NULL,
    prefix character varying(20) NOT NULL,
    price double precision NOT NULL,
    flag boolean NOT NULL,
    email character varying(100),
    created timestamp with time zone NOT NULL,
    last_modified timestamp with time zone NOT NULL
);


ALTER TABLE public.api_voucher OWNER TO postgres;

--
-- Name: api_voucher_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_voucher_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_voucher_id_seq OWNER TO postgres;

--
-- Name: api_voucher_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_voucher_id_seq OWNED BY public.api_voucher.id;


--
-- Name: api_xenditpayment; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_xenditpayment (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    transaction_id character varying(100) NOT NULL,
    issue character varying(100),
    handled boolean NOT NULL,
    voucher character varying(100)
);


ALTER TABLE public.api_xenditpayment OWNER TO postgres;

--
-- Name: api_xenditpayment_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_xenditpayment_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_xenditpayment_id_seq OWNER TO postgres;

--
-- Name: api_xenditpayment_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_xenditpayment_id_seq OWNED BY public.api_xenditpayment.id;


--
-- Name: api_yolaactivationcode; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.api_yolaactivationcode (
    id integer NOT NULL,
    code character varying(200) NOT NULL,
    code_type character varying(200),
    used boolean NOT NULL,
    referent_id character varying(200),
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.api_yolaactivationcode OWNER TO postgres;

--
-- Name: api_yolaactivationcode_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.api_yolaactivationcode_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.api_yolaactivationcode_id_seq OWNER TO postgres;

--
-- Name: api_yolaactivationcode_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.api_yolaactivationcode_id_seq OWNED BY public.api_yolaactivationcode.id;


--
-- Name: auth_group; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.auth_group (
    id integer NOT NULL,
    name character varying(150) NOT NULL
);


ALTER TABLE public.auth_group OWNER TO postgres;

--
-- Name: auth_group_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.auth_group_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.auth_group_id_seq OWNER TO postgres;

--
-- Name: auth_group_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.auth_group_id_seq OWNED BY public.auth_group.id;


--
-- Name: auth_group_permissions; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.auth_group_permissions (
    id integer NOT NULL,
    group_id integer NOT NULL,
    permission_id integer NOT NULL
);


ALTER TABLE public.auth_group_permissions OWNER TO postgres;

--
-- Name: auth_group_permissions_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.auth_group_permissions_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.auth_group_permissions_id_seq OWNER TO postgres;

--
-- Name: auth_group_permissions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.auth_group_permissions_id_seq OWNED BY public.auth_group_permissions.id;


--
-- Name: auth_permission; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.auth_permission (
    id integer NOT NULL,
    name character varying(255) NOT NULL,
    content_type_id integer NOT NULL,
    codename character varying(100) NOT NULL
);


ALTER TABLE public.auth_permission OWNER TO postgres;

--
-- Name: auth_permission_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.auth_permission_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.auth_permission_id_seq OWNER TO postgres;

--
-- Name: auth_permission_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.auth_permission_id_seq OWNED BY public.auth_permission.id;


--
-- Name: auth_user; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.auth_user (
    id integer NOT NULL,
    password character varying(128) NOT NULL,
    last_login timestamp with time zone,
    is_superuser boolean NOT NULL,
    username character varying(150) NOT NULL,
    first_name character varying(150) NOT NULL,
    last_name character varying(150) NOT NULL,
    email character varying(254) NOT NULL,
    is_staff boolean NOT NULL,
    is_active boolean NOT NULL,
    date_joined timestamp with time zone NOT NULL
);


ALTER TABLE public.auth_user OWNER TO postgres;

--
-- Name: auth_user_groups; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.auth_user_groups (
    id integer NOT NULL,
    user_id integer NOT NULL,
    group_id integer NOT NULL
);


ALTER TABLE public.auth_user_groups OWNER TO postgres;

--
-- Name: auth_user_groups_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.auth_user_groups_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.auth_user_groups_id_seq OWNER TO postgres;

--
-- Name: auth_user_groups_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.auth_user_groups_id_seq OWNED BY public.auth_user_groups.id;


--
-- Name: auth_user_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.auth_user_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.auth_user_id_seq OWNER TO postgres;

--
-- Name: auth_user_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.auth_user_id_seq OWNED BY public.auth_user.id;


--
-- Name: auth_user_user_permissions; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.auth_user_user_permissions (
    id integer NOT NULL,
    user_id integer NOT NULL,
    permission_id integer NOT NULL
);


ALTER TABLE public.auth_user_user_permissions OWNER TO postgres;

--
-- Name: auth_user_user_permissions_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.auth_user_user_permissions_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.auth_user_user_permissions_id_seq OWNER TO postgres;

--
-- Name: auth_user_user_permissions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.auth_user_user_permissions_id_seq OWNED BY public.auth_user_user_permissions.id;


--
-- Name: combo_basicproduct; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.combo_basicproduct (
    id integer NOT NULL,
    product_code character varying(50) NOT NULL,
    product_name character varying(250) NOT NULL,
    product_type character varying(50) NOT NULL,
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.combo_basicproduct OWNER TO postgres;

--
-- Name: combo_basicproduct_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.combo_basicproduct_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.combo_basicproduct_id_seq OWNER TO postgres;

--
-- Name: combo_basicproduct_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.combo_basicproduct_id_seq OWNED BY public.combo_basicproduct.id;


--
-- Name: combo_basicproducttype; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.combo_basicproducttype (
    id integer NOT NULL,
    "ProductType" character varying(50) NOT NULL
);


ALTER TABLE public.combo_basicproducttype OWNER TO postgres;

--
-- Name: combo_basicproducttype_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.combo_basicproducttype_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.combo_basicproducttype_id_seq OWNER TO postgres;

--
-- Name: combo_basicproducttype_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.combo_basicproducttype_id_seq OWNED BY public.combo_basicproducttype.id;


--
-- Name: combo_combo; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.combo_combo (
    id integer NOT NULL,
    combo_name character varying(250) NOT NULL,
    data jsonb,
    active integer,
    effective timestamp with time zone NOT NULL,
    expire timestamp with time zone NOT NULL,
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL,
    combo_currency character varying(20),
    combo_prefix character varying(20),
    allow_discount integer
);


ALTER TABLE public.combo_combo OWNER TO postgres;

--
-- Name: combo_combo_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.combo_combo_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.combo_combo_id_seq OWNER TO postgres;

--
-- Name: combo_combo_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.combo_combo_id_seq OWNED BY public.combo_combo.id;


--
-- Name: configuration_adminip; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.configuration_adminip (
    id integer NOT NULL,
    ip character varying(100) NOT NULL,
    who character varying(100) NOT NULL,
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.configuration_adminip OWNER TO postgres;

--
-- Name: configuration_adminip_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.configuration_adminip_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.configuration_adminip_id_seq OWNER TO postgres;

--
-- Name: configuration_adminip_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.configuration_adminip_id_seq OWNED BY public.configuration_adminip.id;


--
-- Name: configuration_configuration; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.configuration_configuration (
    id integer NOT NULL,
    name character varying(100) NOT NULL,
    info jsonb,
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.configuration_configuration OWNER TO postgres;

--
-- Name: configuration_configuration_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.configuration_configuration_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.configuration_configuration_id_seq OWNER TO postgres;

--
-- Name: configuration_configuration_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.configuration_configuration_id_seq OWNED BY public.configuration_configuration.id;


--
-- Name: configuration_revenuetrackingsheet; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.configuration_revenuetrackingsheet (
    id integer NOT NULL,
    year integer NOT NULL,
    sheet_id character varying(100) NOT NULL,
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.configuration_revenuetrackingsheet OWNER TO postgres;

--
-- Name: configuration_revenuetrackingsheet_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.configuration_revenuetrackingsheet_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.configuration_revenuetrackingsheet_id_seq OWNER TO postgres;

--
-- Name: configuration_revenuetrackingsheet_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.configuration_revenuetrackingsheet_id_seq OWNED BY public.configuration_revenuetrackingsheet.id;


--
-- Name: dhl_shipment; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.dhl_shipment (
    dhl_id character varying(200) NOT NULL,
    delivery_status character varying(5) NOT NULL,
    remitted boolean NOT NULL,
    fpt_sms_order_id character varying(200),
    delivery_message character varying(200),
    partner character varying(20),
    created timestamp with time zone,
    last_modified timestamp with time zone
);


ALTER TABLE public.dhl_shipment OWNER TO postgres;

--
-- Name: dhl_token; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.dhl_token (
    id integer NOT NULL,
    access_token character varying(200) NOT NULL,
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.dhl_token OWNER TO postgres;

--
-- Name: dhl_token_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.dhl_token_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.dhl_token_id_seq OWNER TO postgres;

--
-- Name: dhl_token_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.dhl_token_id_seq OWNED BY public.dhl_token.id;


--
-- Name: discount_discountcode; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.discount_discountcode (
    code character varying(20) NOT NULL,
    currency character varying(100),
    prefix character varying(200),
    one_month_percent numeric(5,2) NOT NULL,
    three_month_percent numeric(5,2) NOT NULL,
    six_months_percent numeric(5,2) NOT NULL,
    one_year_percent numeric(5,2) NOT NULL,
    lifetime_percent numeric(5,2) NOT NULL,
    one_month_money numeric(10,2) NOT NULL,
    three_month_money numeric(10,2) NOT NULL,
    six_months_money numeric(10,2) NOT NULL,
    one_year_money numeric(10,2) NOT NULL,
    lifetime_money numeric(10,2) NOT NULL,
    effective timestamp with time zone NOT NULL,
    expire timestamp with time zone NOT NULL,
    created timestamp with time zone NOT NULL,
    last_modified timestamp with time zone NOT NULL,
    allow_methods character varying(100),
    not_allow_methods character varying(100),
    applied integer,
    quantity integer,
    message character varying(300) NOT NULL,
    lead_source character varying(200),
    "unique" boolean,
    is_base_price boolean,
    two_years_money numeric(10,2) NOT NULL,
    two_years_percent numeric(5,2) NOT NULL,
    one_month_bogo character varying(100),
    three_months_bogo character varying(100),
    six_months_bogo character varying(100),
    one_year_bogo character varying(100),
    two_years_bogo character varying(100),
    lifetime_bogo character varying(100),
    oxford_advanced_money numeric(10,2) NOT NULL,
    oxford_advanced_percent numeric(5,2) NOT NULL,
    oxford_all_books_money numeric(10,2) NOT NULL,
    oxford_all_books_percent numeric(5,2) NOT NULL,
    oxford_elementary_money numeric(10,2) NOT NULL,
    oxford_elementary_percent numeric(5,2) NOT NULL,
    oxford_intermediate_money numeric(10,2) NOT NULL,
    oxford_intermediate_percent numeric(5,2) NOT NULL,
    oxford_pre_intermediate_money numeric(10,2) NOT NULL,
    oxford_pre_intermediate_percent numeric(5,2) NOT NULL,
    oxford_starter_money numeric(10,2) NOT NULL,
    oxford_starter_percent numeric(5,2) NOT NULL,
    oxford_upper_intermediate_money numeric(10,2) NOT NULL,
    oxford_upper_intermediate_percent numeric(5,2) NOT NULL,
    book_2_lifetime_toefl_hpc_money numeric(10,2) NOT NULL,
    book_2_lifetime_toefl_hpc_percent numeric(5,2) NOT NULL,
    book_3_lifetime_ready_ielts_hpc_money numeric(10,2) NOT NULL,
    book_3_lifetime_ready_ielts_hpc_percent numeric(5,2) NOT NULL,
    book_4_lifetime_speaking_ielts_hpc_money numeric(10,2) NOT NULL,
    book_4_lifetime_speaking_ielts_hpc_percent numeric(5,2) NOT NULL,
    hpc_all_books_money numeric(10,2) NOT NULL,
    hpc_all_books_percent numeric(5,2) NOT NULL,
    book_1_lifetime_toeic_hpc_money numeric(10,2) NOT NULL,
    book_1_lifetime_toeic_hpc_percent numeric(5,2) NOT NULL,
    lifetime_sa_money numeric(10,2) NOT NULL,
    lifetime_sa_percent numeric(5,2) NOT NULL,
    one_month_sa_money numeric(10,2) NOT NULL,
    one_month_sa_percent numeric(5,2) NOT NULL,
    one_year_sa_money numeric(10,2) NOT NULL,
    one_year_sa_percent numeric(5,2) NOT NULL,
    six_months_sa_money numeric(10,2) NOT NULL,
    six_months_sa_percent numeric(5,2) NOT NULL,
    three_month_sa_money numeric(10,2) NOT NULL,
    three_month_sa_percent numeric(5,2) NOT NULL,
    two_years_sa_money numeric(10,2) NOT NULL,
    two_years_sa_percent numeric(5,2) NOT NULL,
    one_month_premium_money numeric(10,2) NOT NULL,
    one_month_premium_percent numeric(5,2) NOT NULL,
    one_year_premium_money numeric(10,2) NOT NULL,
    one_year_premium_percent numeric(5,2) NOT NULL,
    three_months_premium_money numeric(10,2) NOT NULL,
    three_months_premium_percent numeric(5,2) NOT NULL,
    lifetime_membership_ai_role_play_sa_money numeric(10,2) NOT NULL,
    lifetime_membership_ai_role_play_sa_percent numeric(5,2) NOT NULL,
    combo_ielts_band_6_7_9_money numeric(10,2) NOT NULL,
    combo_ielts_band_6_7_9_percent numeric(5,2) NOT NULL
);


ALTER TABLE public.discount_discountcode OWNER TO postgres;

--
-- Name: discount_discountcoderestriction; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.discount_discountcoderestriction (
    id integer NOT NULL,
    code character varying(20) NOT NULL,
    allow jsonb
);


ALTER TABLE public.discount_discountcoderestriction OWNER TO postgres;

--
-- Name: discount_discountcoderestriction_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.discount_discountcoderestriction_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.discount_discountcoderestriction_id_seq OWNER TO postgres;

--
-- Name: discount_discountcoderestriction_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.discount_discountcoderestriction_id_seq OWNED BY public.discount_discountcoderestriction.id;


--
-- Name: discount_gotitdiscountcode; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.discount_gotitdiscountcode (
    id integer NOT NULL,
    code character varying(20) NOT NULL,
    user_id character varying(100) NOT NULL,
    used boolean NOT NULL,
    "using" boolean NOT NULL,
    apply_times integer NOT NULL,
    flag boolean NOT NULL,
    created timestamp with time zone NOT NULL,
    last_modified timestamp with time zone NOT NULL
);


ALTER TABLE public.discount_gotitdiscountcode OWNER TO postgres;

--
-- Name: discount_gotitdiscountcode_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.discount_gotitdiscountcode_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.discount_gotitdiscountcode_id_seq OWNER TO postgres;

--
-- Name: discount_gotitdiscountcode_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.discount_gotitdiscountcode_id_seq OWNED BY public.discount_gotitdiscountcode.id;


--
-- Name: discount_sodexotdiscountcode; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.discount_sodexotdiscountcode (
    id integer NOT NULL,
    code character varying(20) NOT NULL,
    user_id character varying(100) NOT NULL,
    used boolean NOT NULL,
    "using" boolean NOT NULL,
    apply_times integer NOT NULL,
    flag boolean NOT NULL,
    created timestamp with time zone NOT NULL,
    last_modified timestamp with time zone NOT NULL
);


ALTER TABLE public.discount_sodexotdiscountcode OWNER TO postgres;

--
-- Name: discount_sodexotdiscountcode_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.discount_sodexotdiscountcode_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.discount_sodexotdiscountcode_id_seq OWNER TO postgres;

--
-- Name: discount_sodexotdiscountcode_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.discount_sodexotdiscountcode_id_seq OWNED BY public.discount_sodexotdiscountcode.id;


--
-- Name: discount_uniquediscountcode; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.discount_uniquediscountcode (
    unique_code character varying(40) NOT NULL,
    discount_code character varying(20),
    used boolean NOT NULL,
    "using" boolean NOT NULL,
    flag boolean NOT NULL,
    method character varying(30),
    membership character varying(250),
    price numeric(10,2) NOT NULL,
    prefix character varying(200),
    lead_source character varying(200),
    created timestamp with time zone NOT NULL,
    last_modified timestamp with time zone NOT NULL,
    apply_times integer NOT NULL,
    input_code character varying(40)
);


ALTER TABLE public.discount_uniquediscountcode OWNER TO postgres;

--
-- Name: django_admin_log; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.django_admin_log (
    id integer NOT NULL,
    action_time timestamp with time zone NOT NULL,
    object_id text,
    object_repr character varying(200) NOT NULL,
    action_flag smallint NOT NULL,
    change_message text NOT NULL,
    content_type_id integer,
    user_id integer NOT NULL,
    CONSTRAINT django_admin_log_action_flag_check CHECK ((action_flag >= 0))
);


ALTER TABLE public.django_admin_log OWNER TO postgres;

--
-- Name: django_admin_log_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.django_admin_log_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.django_admin_log_id_seq OWNER TO postgres;

--
-- Name: django_admin_log_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.django_admin_log_id_seq OWNED BY public.django_admin_log.id;


--
-- Name: django_content_type; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.django_content_type (
    id integer NOT NULL,
    app_label character varying(100) NOT NULL,
    model character varying(100) NOT NULL
);


ALTER TABLE public.django_content_type OWNER TO postgres;

--
-- Name: django_content_type_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.django_content_type_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.django_content_type_id_seq OWNER TO postgres;

--
-- Name: django_content_type_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.django_content_type_id_seq OWNED BY public.django_content_type.id;


--
-- Name: django_migrations; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.django_migrations (
    id integer NOT NULL,
    app character varying(255) NOT NULL,
    name character varying(255) NOT NULL,
    applied timestamp with time zone NOT NULL
);


ALTER TABLE public.django_migrations OWNER TO postgres;

--
-- Name: django_migrations_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.django_migrations_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.django_migrations_id_seq OWNER TO postgres;

--
-- Name: django_migrations_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.django_migrations_id_seq OWNED BY public.django_migrations.id;


--
-- Name: django_session; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.django_session (
    session_key character varying(40) NOT NULL,
    session_data text NOT NULL,
    expire_date timestamp with time zone NOT NULL
);


ALTER TABLE public.django_session OWNER TO postgres;

--
-- Name: growth_pageconfig; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.growth_pageconfig (
    id integer NOT NULL,
    url_id character varying(100) NOT NULL,
    active integer,
    info jsonb,
    effective timestamp with time zone NOT NULL,
    expire timestamp with time zone NOT NULL,
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.growth_pageconfig OWNER TO postgres;

--
-- Name: growth_pageconfig_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.growth_pageconfig_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.growth_pageconfig_id_seq OWNER TO postgres;

--
-- Name: growth_pageconfig_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.growth_pageconfig_id_seq OWNED BY public.growth_pageconfig.id;


--
-- Name: influencers_cost; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.influencers_cost (
    year integer NOT NULL,
    month integer NOT NULL,
    cost numeric(9,2),
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL,
    id integer NOT NULL,
    influencer_id_id character varying(100)
);


ALTER TABLE public.influencers_cost OWNER TO postgres;

--
-- Name: influencers_cost_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.influencers_cost_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.influencers_cost_id_seq OWNER TO postgres;

--
-- Name: influencers_cost_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.influencers_cost_id_seq OWNED BY public.influencers_cost.id;


--
-- Name: influencers_influencer; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.influencers_influencer (
    country character varying(10),
    influencer_id character varying(100) NOT NULL,
    paypal_id character varying(100),
    gsheet_id character varying(200),
    default_discount_code character varying(200) NOT NULL,
    discount_code character varying(300) NOT NULL,
    influencer_name character varying(100),
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL,
    template character varying(200),
    active integer,
    extra_info jsonb,
    discount_code_map jsonb,
    lead_source character varying(30),
    promotion_map jsonb,
    template_map jsonb,
    promotion text,
    effective timestamp with time zone NOT NULL,
    expire timestamp with time zone NOT NULL,
    inactive_redirect_link character varying(300),
    comission numeric(5,2) NOT NULL,
    media_source_app character varying(100),
    owner character varying(200),
    start_date timestamp with time zone NOT NULL,
    banner_title jsonb,
    tracking_link character varying(300)
);


ALTER TABLE public.influencers_influencer OWNER TO postgres;

--
-- Name: influencers_membershipprice; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.influencers_membershipprice (
    id integer NOT NULL,
    country character varying(25) NOT NULL,
    one_month numeric(5,2) NOT NULL,
    three_month numeric(5,2) NOT NULL,
    six_months numeric(5,2) NOT NULL,
    one_year numeric(5,2) NOT NULL,
    lifetime numeric(5,2) NOT NULL,
    created numeric(5,2) NOT NULL,
    updated numeric(5,2) NOT NULL,
    data jsonb
);


ALTER TABLE public.influencers_membershipprice OWNER TO postgres;

--
-- Name: influencers_membershipprice_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.influencers_membershipprice_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.influencers_membershipprice_id_seq OWNER TO postgres;

--
-- Name: influencers_membershipprice_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.influencers_membershipprice_id_seq OWNED BY public.influencers_membershipprice.id;


--
-- Name: influencers_partnership; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.influencers_partnership (
    id integer NOT NULL,
    first_name character varying(100),
    last_name character varying(100),
    email character varying(200),
    phone character varying(20),
    company_name character varying(256),
    job_title character varying(200),
    city character varying(200),
    country character varying(128) NOT NULL,
    detail_inquiry text,
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL,
    hubspot_resp jsonb
);


ALTER TABLE public.influencers_partnership OWNER TO postgres;

--
-- Name: influencers_partnership_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.influencers_partnership_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.influencers_partnership_id_seq OWNER TO postgres;

--
-- Name: influencers_partnership_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.influencers_partnership_id_seq OWNED BY public.influencers_partnership.id;


--
-- Name: influencers_partnershipnew; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.influencers_partnershipnew (
    id integer NOT NULL,
    first_name character varying(100),
    last_name character varying(100),
    email character varying(200),
    contact character varying(200),
    contact_type character varying(100),
    company_name character varying(256),
    country character varying(128) NOT NULL,
    social_media_link character varying(200),
    website_link character varying(200),
    publisher_already character varying(10),
    how_you_promote text,
    why_elsa text,
    comments text,
    hubspot_resp jsonb,
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.influencers_partnershipnew OWNER TO postgres;

--
-- Name: influencers_partnershipnew_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.influencers_partnershipnew_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.influencers_partnershipnew_id_seq OWNER TO postgres;

--
-- Name: influencers_partnershipnew_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.influencers_partnershipnew_id_seq OWNED BY public.influencers_partnershipnew.id;


--
-- Name: logs_logevent; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.logs_logevent (
    id integer NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone,
    "user" character varying(100) NOT NULL,
    ip character varying(100) NOT NULL,
    scope character varying(100) NOT NULL
);


ALTER TABLE public.logs_logevent OWNER TO postgres;

--
-- Name: logs_logevent_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.logs_logevent_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.logs_logevent_id_seq OWNER TO postgres;

--
-- Name: logs_logevent_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.logs_logevent_id_seq OWNED BY public.logs_logevent.id;


--
-- Name: payoo_mojoorder; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payoo_mojoorder (
    order_no character varying(200) NOT NULL,
    session character varying(500) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.payoo_mojoorder OWNER TO postgres;

--
-- Name: payoo_momoorder; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payoo_momoorder (
    order_no character varying(200) NOT NULL,
    session character varying(500) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.payoo_momoorder OWNER TO postgres;

--
-- Name: payoo_my2p2cindoorder; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payoo_my2p2cindoorder (
    order_no character varying(200) NOT NULL,
    session character varying(500) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.payoo_my2p2cindoorder OWNER TO postgres;

--
-- Name: payoo_my2p2cvietnamorder; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payoo_my2p2cvietnamorder (
    order_no character varying(200) NOT NULL,
    session character varying(500) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.payoo_my2p2cvietnamorder OWNER TO postgres;

--
-- Name: payoo_payooorder; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payoo_payooorder (
    order_no character varying(200) NOT NULL,
    session character varying(500) NOT NULL,
    created timestamp with time zone,
    data jsonb,
    updated timestamp with time zone
);


ALTER TABLE public.payoo_payooorder OWNER TO postgres;

--
-- Name: payoo_payooorder2; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payoo_payooorder2 (
    order_no character varying(200) NOT NULL,
    session character varying(500) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.payoo_payooorder2 OWNER TO postgres;

--
-- Name: payoo_paypalindoorder; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payoo_paypalindoorder (
    order_no character varying(200) NOT NULL,
    session character varying(500) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.payoo_paypalindoorder OWNER TO postgres;

--
-- Name: payoo_paypalorder; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payoo_paypalorder (
    order_no character varying(200) NOT NULL,
    session character varying(500) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.payoo_paypalorder OWNER TO postgres;

--
-- Name: payoo_paypaltaiwanorder; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payoo_paypaltaiwanorder (
    order_no character varying(200) NOT NULL,
    session character varying(500) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.payoo_paypaltaiwanorder OWNER TO postgres;

--
-- Name: payoo_paypalvietnamorder; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payoo_paypalvietnamorder (
    order_no character varying(200) NOT NULL,
    session character varying(500) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.payoo_paypalvietnamorder OWNER TO postgres;

--
-- Name: payoo_shopeeorder; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payoo_shopeeorder (
    order_no character varying(200) NOT NULL,
    session character varying(500) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.payoo_shopeeorder OWNER TO postgres;

--
-- Name: payoo_stripeonetimeorder; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payoo_stripeonetimeorder (
    order_no character varying(200) NOT NULL,
    session character varying(500) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.payoo_stripeonetimeorder OWNER TO postgres;

--
-- Name: payoo_stripesuborder; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payoo_stripesuborder (
    order_no character varying(200) NOT NULL,
    session character varying(500) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.payoo_stripesuborder OWNER TO postgres;

--
-- Name: payoo_vietnamorder; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payoo_vietnamorder (
    order_no character varying(200) NOT NULL,
    session character varying(500) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.payoo_vietnamorder OWNER TO postgres;

--
-- Name: payoo_xenditorder; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.payoo_xenditorder (
    order_no character varying(200) NOT NULL,
    session character varying(500) NOT NULL,
    data jsonb,
    created timestamp with time zone,
    updated timestamp with time zone
);


ALTER TABLE public.payoo_xenditorder OWNER TO postgres;

--
-- Name: social_auth_association; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.social_auth_association (
    id integer NOT NULL,
    server_url character varying(255) NOT NULL,
    handle character varying(255) NOT NULL,
    secret character varying(255) NOT NULL,
    issued integer NOT NULL,
    lifetime integer NOT NULL,
    assoc_type character varying(64) NOT NULL
);


ALTER TABLE public.social_auth_association OWNER TO postgres;

--
-- Name: social_auth_association_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.social_auth_association_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.social_auth_association_id_seq OWNER TO postgres;

--
-- Name: social_auth_association_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.social_auth_association_id_seq OWNED BY public.social_auth_association.id;


--
-- Name: social_auth_code; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.social_auth_code (
    id integer NOT NULL,
    email character varying(254) NOT NULL,
    code character varying(32) NOT NULL,
    verified boolean NOT NULL,
    "timestamp" timestamp with time zone NOT NULL
);


ALTER TABLE public.social_auth_code OWNER TO postgres;

--
-- Name: social_auth_code_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.social_auth_code_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.social_auth_code_id_seq OWNER TO postgres;

--
-- Name: social_auth_code_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.social_auth_code_id_seq OWNED BY public.social_auth_code.id;


--
-- Name: social_auth_nonce; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.social_auth_nonce (
    id integer NOT NULL,
    server_url character varying(255) NOT NULL,
    "timestamp" integer NOT NULL,
    salt character varying(65) NOT NULL
);


ALTER TABLE public.social_auth_nonce OWNER TO postgres;

--
-- Name: social_auth_nonce_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.social_auth_nonce_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.social_auth_nonce_id_seq OWNER TO postgres;

--
-- Name: social_auth_nonce_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.social_auth_nonce_id_seq OWNED BY public.social_auth_nonce.id;


--
-- Name: social_auth_partial; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.social_auth_partial (
    id integer NOT NULL,
    token character varying(32) NOT NULL,
    next_step smallint NOT NULL,
    backend character varying(32) NOT NULL,
    data text NOT NULL,
    "timestamp" timestamp with time zone NOT NULL,
    CONSTRAINT social_auth_partial_next_step_check CHECK ((next_step >= 0))
);


ALTER TABLE public.social_auth_partial OWNER TO postgres;

--
-- Name: social_auth_partial_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.social_auth_partial_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.social_auth_partial_id_seq OWNER TO postgres;

--
-- Name: social_auth_partial_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.social_auth_partial_id_seq OWNED BY public.social_auth_partial.id;


--
-- Name: social_auth_usersocialauth; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.social_auth_usersocialauth (
    id integer NOT NULL,
    provider character varying(32) NOT NULL,
    uid character varying(255) NOT NULL,
    extra_data text NOT NULL,
    user_id integer NOT NULL,
    created timestamp with time zone NOT NULL,
    modified timestamp with time zone NOT NULL
);


ALTER TABLE public.social_auth_usersocialauth OWNER TO postgres;

--
-- Name: social_auth_usersocialauth_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.social_auth_usersocialauth_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.social_auth_usersocialauth_id_seq OWNER TO postgres;

--
-- Name: social_auth_usersocialauth_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.social_auth_usersocialauth_id_seq OWNED BY public.social_auth_usersocialauth.id;


--
-- Name: speech_analyzer_pageconfig; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.speech_analyzer_pageconfig (
    id integer NOT NULL,
    url_id character varying(100) NOT NULL,
    active integer,
    info jsonb,
    codes character varying(200) NOT NULL,
    effective timestamp with time zone NOT NULL,
    expire timestamp with time zone NOT NULL,
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.speech_analyzer_pageconfig OWNER TO postgres;

--
-- Name: speech_analyzer_pageconfig_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.speech_analyzer_pageconfig_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.speech_analyzer_pageconfig_id_seq OWNER TO postgres;

--
-- Name: speech_analyzer_pageconfig_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.speech_analyzer_pageconfig_id_seq OWNED BY public.speech_analyzer_pageconfig.id;


--
-- Name: zohoelsa_leads; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.zohoelsa_leads (
    id integer NOT NULL,
    membership character varying(300) NOT NULL,
    name character varying(30) NOT NULL,
    email character varying(50) NOT NULL,
    phone character varying(11) NOT NULL,
    lead_source character varying(30) NOT NULL,
    address character varying(100) NOT NULL,
    "CRMID" character varying(100) NOT NULL,
    utm_source character varying(100),
    utm_campaign character varying(100),
    facebook_adset character varying(100),
    created timestamp with time zone NOT NULL,
    deal_id character varying(100),
    utm_content character varying(100),
    utm_term character varying(100),
    discount_code character varying(100),
    extra_col character varying(300),
    data jsonb
);


ALTER TABLE public.zohoelsa_leads OWNER TO postgres;

--
-- Name: zohoelsa_leads_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.zohoelsa_leads_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.zohoelsa_leads_id_seq OWNER TO postgres;

--
-- Name: zohoelsa_leads_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.zohoelsa_leads_id_seq OWNED BY public.zohoelsa_leads.id;


--
-- Name: zohoelsa_leadsfake; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.zohoelsa_leadsfake (
    id integer NOT NULL,
    membership character varying(300) NOT NULL,
    name character varying(30) NOT NULL,
    email character varying(50) NOT NULL,
    phone character varying(11) NOT NULL,
    lead_source character varying(30) NOT NULL,
    address character varying(100) NOT NULL,
    crmid_fake character varying(100),
    deal_id character varying(100),
    utm_source character varying(100),
    utm_campaign character varying(100),
    utm_term character varying(100),
    utm_content character varying(100),
    facebook_adset character varying(100),
    discount_code character varying(20),
    created timestamp with time zone NOT NULL,
    extra_col character varying(300),
    extra_crmid text,
    flag boolean,
    data jsonb
);


ALTER TABLE public.zohoelsa_leadsfake OWNER TO postgres;

--
-- Name: zohoelsa_leadsfake_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.zohoelsa_leadsfake_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.zohoelsa_leadsfake_id_seq OWNER TO postgres;

--
-- Name: zohoelsa_leadsfake_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.zohoelsa_leadsfake_id_seq OWNED BY public.zohoelsa_leadsfake.id;


--
-- Name: zohoelsa_leadsfakehistory; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.zohoelsa_leadsfakehistory (
    id integer NOT NULL,
    membership character varying(300) NOT NULL,
    name character varying(30) NOT NULL,
    email character varying(50) NOT NULL,
    phone character varying(11) NOT NULL,
    lead_source character varying(30) NOT NULL,
    address character varying(100) NOT NULL,
    crmid_fake character varying(100),
    deal_id character varying(100),
    utm_source character varying(100),
    utm_campaign character varying(100),
    utm_term character varying(100),
    utm_content character varying(100),
    facebook_adset character varying(100),
    discount_code character varying(20),
    created timestamp with time zone NOT NULL,
    extra_col character varying(300),
    extra_crmid text,
    flag boolean,
    data jsonb
);


ALTER TABLE public.zohoelsa_leadsfakehistory OWNER TO postgres;

--
-- Name: zohoelsa_leadsfakehistory_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.zohoelsa_leadsfakehistory_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.zohoelsa_leadsfakehistory_id_seq OWNER TO postgres;

--
-- Name: zohoelsa_leadsfakehistory_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.zohoelsa_leadsfakehistory_id_seq OWNED BY public.zohoelsa_leadsfakehistory.id;


--
-- Name: zohoelsa_leadsglobal; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.zohoelsa_leadsglobal (
    id integer NOT NULL,
    crm_id character varying(300),
    membership character varying(300),
    name character varying(30),
    email character varying(50) NOT NULL,
    phone character varying(11),
    lead_source character varying(30) NOT NULL,
    country character varying(5),
    discount_code character varying(20),
    search character varying(300),
    data jsonb,
    gclid_field character varying(50),
    voucher character varying(30),
    paypal_tx character varying(30),
    paypal_data jsonb,
    list_price numeric(10,2) NOT NULL,
    discount_price numeric(10,2) NOT NULL,
    discount_second_code character varying(30),
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.zohoelsa_leadsglobal OWNER TO postgres;

--
-- Name: zohoelsa_leadsglobal_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.zohoelsa_leadsglobal_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.zohoelsa_leadsglobal_id_seq OWNER TO postgres;

--
-- Name: zohoelsa_leadsglobal_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.zohoelsa_leadsglobal_id_seq OWNED BY public.zohoelsa_leadsglobal.id;


--
-- Name: zohoelsa_leadsglobalhistory; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.zohoelsa_leadsglobalhistory (
    id integer NOT NULL,
    crm_id character varying(300),
    membership character varying(300),
    name character varying(30),
    email character varying(50) NOT NULL,
    phone character varying(11),
    lead_source character varying(30) NOT NULL,
    country character varying(5),
    discount_code character varying(20),
    search character varying(300),
    data jsonb,
    gclid_field character varying(50),
    voucher character varying(30),
    paypal_tx character varying(30),
    paypal_data jsonb,
    list_price numeric(10,2) NOT NULL,
    discount_price numeric(10,2) NOT NULL,
    discount_second_code character varying(30),
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.zohoelsa_leadsglobalhistory OWNER TO postgres;

--
-- Name: zohoelsa_leadsglobalhistory_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.zohoelsa_leadsglobalhistory_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.zohoelsa_leadsglobalhistory_id_seq OWNER TO postgres;

--
-- Name: zohoelsa_leadsglobalhistory_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.zohoelsa_leadsglobalhistory_id_seq OWNED BY public.zohoelsa_leadsglobalhistory.id;


--
-- Name: zohoelsa_leadshistory; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.zohoelsa_leadshistory (
    id integer NOT NULL,
    membership character varying(300) NOT NULL,
    name character varying(30) NOT NULL,
    email character varying(50) NOT NULL,
    phone character varying(11) NOT NULL,
    lead_source character varying(30) NOT NULL,
    address character varying(100) NOT NULL,
    "CRMID" character varying(100) NOT NULL,
    deal_id character varying(100),
    utm_source character varying(100),
    utm_campaign character varying(100),
    utm_term character varying(100),
    utm_content character varying(100),
    facebook_adset character varying(100),
    discount_code character varying(100),
    created timestamp with time zone NOT NULL,
    extra_col character varying(300),
    data jsonb
);


ALTER TABLE public.zohoelsa_leadshistory OWNER TO postgres;

--
-- Name: zohoelsa_leadshistory_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.zohoelsa_leadshistory_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.zohoelsa_leadshistory_id_seq OWNER TO postgres;

--
-- Name: zohoelsa_leadshistory_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.zohoelsa_leadshistory_id_seq OWNED BY public.zohoelsa_leadshistory.id;


--
-- Name: zohoelsa_token; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.zohoelsa_token (
    id integer NOT NULL,
    access_token character varying(200) NOT NULL,
    created timestamp with time zone NOT NULL,
    updated timestamp with time zone NOT NULL
);


ALTER TABLE public.zohoelsa_token OWNER TO postgres;

--
-- Name: zohoelsa_token_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

CREATE SEQUENCE public.zohoelsa_token_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER TABLE public.zohoelsa_token_id_seq OWNER TO postgres;

--
-- Name: zohoelsa_token_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: postgres
--

ALTER SEQUENCE public.zohoelsa_token_id_seq OWNED BY public.zohoelsa_token.id;


--
-- Name: api_accesstradecpqlmodel id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_accesstradecpqlmodel ALTER COLUMN id SET DEFAULT nextval('public.api_accesstradecpqlmodel_id_seq'::regclass);


--
-- Name: api_accesstradecpqlmodelhistory id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_accesstradecpqlmodelhistory ALTER COLUMN id SET DEFAULT nextval('public.api_accesstradecpqlmodelhistory_id_seq'::regclass);


--
-- Name: api_affiliatetracking id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_affiliatetracking ALTER COLUMN id SET DEFAULT nextval('public.api_affiliatetracking_id_seq'::regclass);


--
-- Name: api_assessmenttestaction id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_assessmenttestaction ALTER COLUMN id SET DEFAULT nextval('public.api_assessmenttestaction_id_seq'::regclass);


--
-- Name: api_assessmenttestuser id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_assessmenttestuser ALTER COLUMN id SET DEFAULT nextval('public.api_assessmenttestuser_id_seq'::regclass);


--
-- Name: api_campaignactiontype id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_campaignactiontype ALTER COLUMN id SET DEFAULT nextval('public.api_campaignactiontype_id_seq'::regclass);


--
-- Name: api_campaignentryids id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_campaignentryids ALTER COLUMN id SET DEFAULT nextval('public.api_campaignentryids_id_seq'::regclass);


--
-- Name: api_campaignk12entryids id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_campaignk12entryids ALTER COLUMN id SET DEFAULT nextval('public.api_campaignk12entryids_id_seq'::regclass);


--
-- Name: api_campaignk12registration id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_campaignk12registration ALTER COLUMN id SET DEFAULT nextval('public.api_campaignk12registration_id_seq'::regclass);


--
-- Name: api_campaignregistration id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_campaignregistration ALTER COLUMN id SET DEFAULT nextval('public.api_campaignregistration_id_seq'::regclass);


--
-- Name: api_chatbotlead id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_chatbotlead ALTER COLUMN id SET DEFAULT nextval('public.api_chatbotlead_id_seq'::regclass);


--
-- Name: api_couponcodefpt id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_couponcodefpt ALTER COLUMN id SET DEFAULT nextval('public.api_couponcodefpt_id_seq'::regclass);


--
-- Name: api_dbgsheet id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_dbgsheet ALTER COLUMN id SET DEFAULT nextval('public.api_dbgsheet_id_seq'::regclass);


--
-- Name: api_externalvouchertracking id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_externalvouchertracking ALTER COLUMN id SET DEFAULT nextval('public.api_externalvouchertracking_id_seq'::regclass);


--
-- Name: api_freevoucheriplimit id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_freevoucheriplimit ALTER COLUMN id SET DEFAULT nextval('public.api_freevoucheriplimit_id_seq'::regclass);


--
-- Name: api_freevoucherphonelimit id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_freevoucherphonelimit ALTER COLUMN id SET DEFAULT nextval('public.api_freevoucherphonelimit_id_seq'::regclass);


--
-- Name: api_fundiinorder id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_fundiinorder ALTER COLUMN id SET DEFAULT nextval('public.api_fundiinorder_id_seq'::regclass);


--
-- Name: api_gsheet id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_gsheet ALTER COLUMN id SET DEFAULT nextval('public.api_gsheet_id_seq'::regclass);


--
-- Name: api_htmlcachekeys id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_htmlcachekeys ALTER COLUMN id SET DEFAULT nextval('public.api_htmlcachekeys_id_seq'::regclass);


--
-- Name: api_hubspotform id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_hubspotform ALTER COLUMN id SET DEFAULT nextval('public.api_hubspotform_id_seq'::regclass);


--
-- Name: api_hubspotjob id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_hubspotjob ALTER COLUMN id SET DEFAULT nextval('public.api_hubspotjob_id_seq'::regclass);


--
-- Name: api_lcdistrictmodel id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_lcdistrictmodel ALTER COLUMN id SET DEFAULT nextval('public.api_lcdistrictmodel_id_seq'::regclass);


--
-- Name: api_lcprovincemodel id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_lcprovincemodel ALTER COLUMN id SET DEFAULT nextval('public.api_lcprovincemodel_id_seq'::regclass);


--
-- Name: api_lcwardmodel id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_lcwardmodel ALTER COLUMN id SET DEFAULT nextval('public.api_lcwardmodel_id_seq'::regclass);


--
-- Name: api_mojopayment id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_mojopayment ALTER COLUMN id SET DEFAULT nextval('public.api_mojopayment_id_seq'::regclass);


--
-- Name: api_ordervat id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_ordervat ALTER COLUMN id SET DEFAULT nextval('public.api_ordervat_id_seq'::regclass);


--
-- Name: api_paypalb2border id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_paypalb2border ALTER COLUMN id SET DEFAULT nextval('public.api_paypalb2border_id_seq'::regclass);


--
-- Name: api_paypalpayment id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_paypalpayment ALTER COLUMN id SET DEFAULT nextval('public.api_paypalpayment_id_seq'::regclass);


--
-- Name: api_paypalpending id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_paypalpending ALTER COLUMN id SET DEFAULT nextval('public.api_paypalpending_id_seq'::regclass);


--
-- Name: api_paypalunverified id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_paypalunverified ALTER COLUMN id SET DEFAULT nextval('public.api_paypalunverified_id_seq'::regclass);


--
-- Name: api_quantityorder id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_quantityorder ALTER COLUMN id SET DEFAULT nextval('public.api_quantityorder_id_seq'::regclass);


--
-- Name: api_raffle id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_raffle ALTER COLUMN id SET DEFAULT nextval('public.api_raffle_id_seq'::regclass);


--
-- Name: api_referral id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_referral ALTER COLUMN id SET DEFAULT nextval('public.api_referral_id_seq'::regclass);


--
-- Name: api_referralpayment id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_referralpayment ALTER COLUMN id SET DEFAULT nextval('public.api_referralpayment_id_seq'::regclass);


--
-- Name: api_subscription id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_subscription ALTER COLUMN id SET DEFAULT nextval('public.api_subscription_id_seq'::regclass);


--
-- Name: api_successpayment id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_successpayment ALTER COLUMN id SET DEFAULT nextval('public.api_successpayment_id_seq'::regclass);


--
-- Name: api_testmodel id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_testmodel ALTER COLUMN id SET DEFAULT nextval('public.api_testmodel_id_seq'::regclass);


--
-- Name: api_trackingleadsource id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_trackingleadsource ALTER COLUMN id SET DEFAULT nextval('public.api_trackingleadsource_id_seq'::regclass);


--
-- Name: api_vipwaitinglist id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_vipwaitinglist ALTER COLUMN id SET DEFAULT nextval('public.api_vipwaitinglist_id_seq'::regclass);


--
-- Name: api_voucher id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_voucher ALTER COLUMN id SET DEFAULT nextval('public.api_voucher_id_seq'::regclass);


--
-- Name: api_xenditpayment id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_xenditpayment ALTER COLUMN id SET DEFAULT nextval('public.api_xenditpayment_id_seq'::regclass);


--
-- Name: api_yolaactivationcode id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_yolaactivationcode ALTER COLUMN id SET DEFAULT nextval('public.api_yolaactivationcode_id_seq'::regclass);


--
-- Name: auth_group id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_group ALTER COLUMN id SET DEFAULT nextval('public.auth_group_id_seq'::regclass);


--
-- Name: auth_group_permissions id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_group_permissions ALTER COLUMN id SET DEFAULT nextval('public.auth_group_permissions_id_seq'::regclass);


--
-- Name: auth_permission id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_permission ALTER COLUMN id SET DEFAULT nextval('public.auth_permission_id_seq'::regclass);


--
-- Name: auth_user id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_user ALTER COLUMN id SET DEFAULT nextval('public.auth_user_id_seq'::regclass);


--
-- Name: auth_user_groups id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_user_groups ALTER COLUMN id SET DEFAULT nextval('public.auth_user_groups_id_seq'::regclass);


--
-- Name: auth_user_user_permissions id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_user_user_permissions ALTER COLUMN id SET DEFAULT nextval('public.auth_user_user_permissions_id_seq'::regclass);


--
-- Name: combo_basicproduct id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.combo_basicproduct ALTER COLUMN id SET DEFAULT nextval('public.combo_basicproduct_id_seq'::regclass);


--
-- Name: combo_basicproducttype id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.combo_basicproducttype ALTER COLUMN id SET DEFAULT nextval('public.combo_basicproducttype_id_seq'::regclass);


--
-- Name: combo_combo id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.combo_combo ALTER COLUMN id SET DEFAULT nextval('public.combo_combo_id_seq'::regclass);


--
-- Name: configuration_adminip id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.configuration_adminip ALTER COLUMN id SET DEFAULT nextval('public.configuration_adminip_id_seq'::regclass);


--
-- Name: configuration_configuration id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.configuration_configuration ALTER COLUMN id SET DEFAULT nextval('public.configuration_configuration_id_seq'::regclass);


--
-- Name: configuration_revenuetrackingsheet id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.configuration_revenuetrackingsheet ALTER COLUMN id SET DEFAULT nextval('public.configuration_revenuetrackingsheet_id_seq'::regclass);


--
-- Name: dhl_token id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.dhl_token ALTER COLUMN id SET DEFAULT nextval('public.dhl_token_id_seq'::regclass);


--
-- Name: discount_discountcoderestriction id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.discount_discountcoderestriction ALTER COLUMN id SET DEFAULT nextval('public.discount_discountcoderestriction_id_seq'::regclass);


--
-- Name: discount_gotitdiscountcode id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.discount_gotitdiscountcode ALTER COLUMN id SET DEFAULT nextval('public.discount_gotitdiscountcode_id_seq'::regclass);


--
-- Name: discount_sodexotdiscountcode id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.discount_sodexotdiscountcode ALTER COLUMN id SET DEFAULT nextval('public.discount_sodexotdiscountcode_id_seq'::regclass);


--
-- Name: django_admin_log id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_admin_log ALTER COLUMN id SET DEFAULT nextval('public.django_admin_log_id_seq'::regclass);


--
-- Name: django_content_type id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_content_type ALTER COLUMN id SET DEFAULT nextval('public.django_content_type_id_seq'::regclass);


--
-- Name: django_migrations id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_migrations ALTER COLUMN id SET DEFAULT nextval('public.django_migrations_id_seq'::regclass);


--
-- Name: growth_pageconfig id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.growth_pageconfig ALTER COLUMN id SET DEFAULT nextval('public.growth_pageconfig_id_seq'::regclass);


--
-- Name: influencers_cost id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.influencers_cost ALTER COLUMN id SET DEFAULT nextval('public.influencers_cost_id_seq'::regclass);


--
-- Name: influencers_membershipprice id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.influencers_membershipprice ALTER COLUMN id SET DEFAULT nextval('public.influencers_membershipprice_id_seq'::regclass);


--
-- Name: influencers_partnership id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.influencers_partnership ALTER COLUMN id SET DEFAULT nextval('public.influencers_partnership_id_seq'::regclass);


--
-- Name: influencers_partnershipnew id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.influencers_partnershipnew ALTER COLUMN id SET DEFAULT nextval('public.influencers_partnershipnew_id_seq'::regclass);


--
-- Name: logs_logevent id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.logs_logevent ALTER COLUMN id SET DEFAULT nextval('public.logs_logevent_id_seq'::regclass);


--
-- Name: social_auth_association id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_auth_association ALTER COLUMN id SET DEFAULT nextval('public.social_auth_association_id_seq'::regclass);


--
-- Name: social_auth_code id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_auth_code ALTER COLUMN id SET DEFAULT nextval('public.social_auth_code_id_seq'::regclass);


--
-- Name: social_auth_nonce id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_auth_nonce ALTER COLUMN id SET DEFAULT nextval('public.social_auth_nonce_id_seq'::regclass);


--
-- Name: social_auth_partial id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_auth_partial ALTER COLUMN id SET DEFAULT nextval('public.social_auth_partial_id_seq'::regclass);


--
-- Name: social_auth_usersocialauth id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_auth_usersocialauth ALTER COLUMN id SET DEFAULT nextval('public.social_auth_usersocialauth_id_seq'::regclass);


--
-- Name: speech_analyzer_pageconfig id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.speech_analyzer_pageconfig ALTER COLUMN id SET DEFAULT nextval('public.speech_analyzer_pageconfig_id_seq'::regclass);


--
-- Name: zohoelsa_leads id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.zohoelsa_leads ALTER COLUMN id SET DEFAULT nextval('public.zohoelsa_leads_id_seq'::regclass);


--
-- Name: zohoelsa_leadsfake id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.zohoelsa_leadsfake ALTER COLUMN id SET DEFAULT nextval('public.zohoelsa_leadsfake_id_seq'::regclass);


--
-- Name: zohoelsa_leadsfakehistory id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.zohoelsa_leadsfakehistory ALTER COLUMN id SET DEFAULT nextval('public.zohoelsa_leadsfakehistory_id_seq'::regclass);


--
-- Name: zohoelsa_leadsglobal id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.zohoelsa_leadsglobal ALTER COLUMN id SET DEFAULT nextval('public.zohoelsa_leadsglobal_id_seq'::regclass);


--
-- Name: zohoelsa_leadsglobalhistory id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.zohoelsa_leadsglobalhistory ALTER COLUMN id SET DEFAULT nextval('public.zohoelsa_leadsglobalhistory_id_seq'::regclass);


--
-- Name: zohoelsa_leadshistory id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.zohoelsa_leadshistory ALTER COLUMN id SET DEFAULT nextval('public.zohoelsa_leadshistory_id_seq'::regclass);


--
-- Name: zohoelsa_token id; Type: DEFAULT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.zohoelsa_token ALTER COLUMN id SET DEFAULT nextval('public.zohoelsa_token_id_seq'::regclass);


--
-- Data for Name: api_accesstradecpqlmodel; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_accesstradecpqlmodel (id, crm_lead_id, accesstrade_conversion_id, data, update_history, qualified, re_checked, close, created, updated) FROM stdin;
\.


--
-- Data for Name: api_accesstradecpqlmodelhistory; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_accesstradecpqlmodelhistory (id, crm_lead_id, accesstrade_conversion_id, data, update_history, qualified, re_checked, close, created, updated) FROM stdin;
\.


--
-- Data for Name: api_affiliatetracking; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_affiliatetracking (id, function, args, kwargs, flag, reason, crm_id, tracking, created, last_modified) FROM stdin;
\.


--
-- Data for Name: api_assessmenttestaction; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_assessmenttestaction (id, client_id, test_id, sentence_id, sentence, score, score_detail, action, created, updated) FROM stdin;
\.


--
-- Data for Name: api_assessmenttestuser; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_assessmenttestuser (id, client_id, cookie_id, elsa_id, crm_id, user_agent, user_info, campaign_info, payment_info, extra_info, created, updated) FROM stdin;
\.


--
-- Data for Name: api_campaignactiontype; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_campaignactiontype (id, data, created, updated, action_name, entry_number, camp_email_reg_id) FROM stdin;
\.


--
-- Data for Name: api_campaignentryids; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_campaignentryids (id, data, created, updated, entry_id, camp_email_reg_id) FROM stdin;
\.


--
-- Data for Name: api_campaignk12entryids; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_campaignk12entryids (id, data, created, updated, deal_email, deal_name, entry_id, camp_email_reg_id, order_entry) FROM stdin;
\.


--
-- Data for Name: api_campaignk12registration; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_campaignk12registration (id, data, created, updated, campaign_code, email, referrals_count, invite_id, lang, deal_name) FROM stdin;
\.


--
-- Data for Name: api_campaignregistration; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_campaignregistration (id, data, created, updated, campaign_code, email, invite_number, invite_link, "order", lang) FROM stdin;
\.


--
-- Data for Name: api_chatbotlead; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_chatbotlead (id, data, created, updated, phone, lead_id, messenger_user_id, email, name) FROM stdin;
\.


--
-- Data for Name: api_codid; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_codid (id, voucher_code, phone) FROM stdin;
\.


--
-- Data for Name: api_couponcodefpt; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_couponcodefpt (id, serial, code, expired_date, type_code, flag) FROM stdin;
\.


--
-- Data for Name: api_dbgsheet; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_dbgsheet (id, sheet_name, "row", email, created, last_modified, flag) FROM stdin;
\.


--
-- Data for Name: api_externalvouchertracking; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_externalvouchertracking (id, function, args, kwargs, flag, reason, provider, created, last_modified) FROM stdin;
\.


--
-- Data for Name: api_freevoucher; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_freevoucher (sms_code, phone, email, name, voucher, quantity, submit_form, image, expire, created, last_modified, sms_number, country, utm_source, json_data) FROM stdin;
\.


--
-- Data for Name: api_freevoucherall; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_freevoucherall (sms_code, phone, email, name, voucher, quantity, submit_form, image, expire, created, last_modified, sms_number, country, utm_source, json_data) FROM stdin;
\.


--
-- Data for Name: api_freevoucheriplimit; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_freevoucheriplimit (id, data, created, updated, ip, discount_code, membership, voucher) FROM stdin;
\.


--
-- Data for Name: api_freevoucherphonelimit; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_freevoucherphonelimit (id, data, created, updated, phone, campaign, membership, sms_number, voucher) FROM stdin;
\.


--
-- Data for Name: api_fundiinorder; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_fundiinorder (id, data, created, updated, order_id, crm_id, type, name, email, phone, voucher, membership, discount_code, lead_source, second_discount_code, price, tag, payment_status, payment_status_meaning) FROM stdin;
\.


--
-- Data for Name: api_gsheet; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_gsheet (id, function, args, kwargs, flag, reason, created, last_modified, email) FROM stdin;
\.


--
-- Data for Name: api_htmlcachekeys; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_htmlcachekeys (id, path, key) FROM stdin;
\.


--
-- Data for Name: api_hubspotform; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_hubspotform (id, data, created, updated, submitted_at, page_url, form_guid, email, contact_id, is_deal, is_write) FROM stdin;
\.


--
-- Data for Name: api_hubspotjob; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_hubspotjob (id, action_args, action_flag, action_time, finished, created_at, updated_at) FROM stdin;
\.


--
-- Data for Name: api_lcdistrictmodel; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_lcdistrictmodel (id, country_code, province_id, district_name, district_name_local, district_name_convert, active) FROM stdin;
\.


--
-- Data for Name: api_lcprovincemodel; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_lcprovincemodel (id, country_code, code, province_name, province_name_local, province_name_convert, active) FROM stdin;
\.


--
-- Data for Name: api_lcwardmodel; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_lcwardmodel (id, country_code, commune_name, commune_name_local, commune_name_convert, district_id, province_id, active) FROM stdin;
\.


--
-- Data for Name: api_mojopayment; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_mojopayment (id, data, created, updated, transaction_id, issue, handled, voucher) FROM stdin;
\.


--
-- Data for Name: api_ordervat; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_ordervat (id, data, created, updated, crm_id, number, company, name, address, email, is_tracked) FROM stdin;
\.


--
-- Data for Name: api_paypalb2border; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_paypalb2border (id, data, created, updated, order_id, discount_code, currency, price, status, transaction_id) FROM stdin;
\.


--
-- Data for Name: api_paypalpayment; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_paypalpayment (id, data, created, updated, transaction_id, issue, handled, voucher) FROM stdin;
\.


--
-- Data for Name: api_paypalpending; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_paypalpending (id, url, email, tx, data, created, updated) FROM stdin;
\.


--
-- Data for Name: api_paypalunverified; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_paypalunverified (id, data, created, updated, url, email, tx, "check", "real") FROM stdin;
\.


--
-- Data for Name: api_quantityorder; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_quantityorder (id, order_id, crm_ids, bundle, register_info, cod_info, payment_info, data, created, updated) FROM stdin;
\.


--
-- Data for Name: api_raffle; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_raffle (id, email) FROM stdin;
\.


--
-- Data for Name: api_referral; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_referral (id, user_id, referral_id, data, created, updated) FROM stdin;
\.


--
-- Data for Name: api_referralpayment; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_referralpayment (id, crm_id, referral_id, data, created, updated) FROM stdin;
\.


--
-- Data for Name: api_subscription; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_subscription (id, data, created, updated, order_id, crm_id, voucher_code, email, reason, is_success, membership, tx) FROM stdin;
\.


--
-- Data for Name: api_successpayment; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_successpayment (id, crm_id, lead_source, method, tracking_id, user_info, payment_info, discount_info, campaign_info, extra_info, created, updated) FROM stdin;
\.


--
-- Data for Name: api_testmodel; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_testmodel (id, data, created, updated) FROM stdin;
\.


--
-- Data for Name: api_trackingleadsource; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_trackingleadsource (id, crm_id, web_tracking_lead_source, data, created, updated) FROM stdin;
\.


--
-- Data for Name: api_vipwaitinglist; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_vipwaitinglist (id, data, created, updated, email, invite_number, invite_id, invite_link, lang, "order") FROM stdin;
\.


--
-- Data for Name: api_voucher; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_voucher (id, voucher_type, voucher, membership, prefix, price, flag, email, created, last_modified) FROM stdin;
\.


--
-- Data for Name: api_xenditpayment; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_xenditpayment (id, data, created, updated, transaction_id, issue, handled, voucher) FROM stdin;
\.


--
-- Data for Name: api_yolaactivationcode; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.api_yolaactivationcode (id, code, code_type, used, referent_id, created, updated) FROM stdin;
\.


--
-- Data for Name: auth_group; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.auth_group (id, name) FROM stdin;
\.


--
-- Data for Name: auth_group_permissions; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.auth_group_permissions (id, group_id, permission_id) FROM stdin;
\.


--
-- Data for Name: auth_permission; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.auth_permission (id, name, content_type_id, codename) FROM stdin;
1	Can add log entry	1	add_logentry
2	Can change log entry	1	change_logentry
3	Can delete log entry	1	delete_logentry
4	Can view log entry	1	view_logentry
5	Can add permission	2	add_permission
6	Can change permission	2	change_permission
7	Can delete permission	2	delete_permission
8	Can view permission	2	view_permission
9	Can add group	3	add_group
10	Can change group	3	change_group
11	Can delete group	3	delete_group
12	Can view group	3	view_group
13	Can add user	4	add_user
14	Can change user	4	change_user
15	Can delete user	4	delete_user
16	Can view user	4	view_user
17	Can add content type	5	add_contenttype
18	Can change content type	5	change_contenttype
19	Can delete content type	5	delete_contenttype
20	Can view content type	5	view_contenttype
21	Can add session	6	add_session
22	Can change session	6	change_session
23	Can delete session	6	delete_session
24	Can view session	6	view_session
25	Can add token	7	add_token
26	Can change token	7	change_token
27	Can delete token	7	delete_token
28	Can view token	7	view_token
29	Can add leads	8	add_leads
30	Can change leads	8	change_leads
31	Can delete leads	8	delete_leads
32	Can view leads	8	view_leads
33	Can add leads fake	9	add_leadsfake
34	Can change leads fake	9	change_leadsfake
35	Can delete leads fake	9	delete_leadsfake
36	Can view leads fake	9	view_leadsfake
37	Can add leads global	10	add_leadsglobal
38	Can change leads global	10	change_leadsglobal
39	Can delete leads global	10	delete_leadsglobal
40	Can view leads global	10	view_leadsglobal
41	Can add shipment	11	add_shipment
42	Can change shipment	11	change_shipment
43	Can delete shipment	11	delete_shipment
44	Can view shipment	11	view_shipment
45	Can add token	12	add_token
46	Can change token	12	change_token
47	Can delete token	12	delete_token
48	Can view token	12	view_token
49	Can add cod id	13	add_codid
50	Can change cod id	13	change_codid
51	Can delete cod id	13	delete_codid
52	Can view cod id	13	view_codid
53	Can add raffle	14	add_raffle
54	Can change raffle	14	change_raffle
55	Can delete raffle	14	delete_raffle
56	Can view raffle	14	view_raffle
57	Can add lc district model	15	add_lcdistrictmodel
58	Can change lc district model	15	change_lcdistrictmodel
59	Can delete lc district model	15	delete_lcdistrictmodel
60	Can view lc district model	15	view_lcdistrictmodel
61	Can add lc province model	16	add_lcprovincemodel
62	Can change lc province model	16	change_lcprovincemodel
63	Can delete lc province model	16	delete_lcprovincemodel
64	Can view lc province model	16	view_lcprovincemodel
65	Can add lc ward model	17	add_lcwardmodel
66	Can change lc ward model	17	change_lcwardmodel
67	Can delete lc ward model	17	delete_lcwardmodel
68	Can view lc ward model	17	view_lcwardmodel
69	Can add free voucher	18	add_freevoucher
70	Can change free voucher	18	change_freevoucher
71	Can delete free voucher	18	delete_freevoucher
72	Can view free voucher	18	view_freevoucher
73	Can add free voucher all	19	add_freevoucherall
74	Can change free voucher all	19	change_freevoucherall
75	Can delete free voucher all	19	delete_freevoucherall
76	Can view free voucher all	19	view_freevoucherall
77	Can add gsheet	20	add_gsheet
78	Can change gsheet	20	change_gsheet
79	Can delete gsheet	20	delete_gsheet
80	Can view gsheet	20	view_gsheet
81	Can add voucher	21	add_voucher
82	Can change voucher	21	change_voucher
83	Can delete voucher	21	delete_voucher
84	Can view voucher	21	view_voucher
85	Can add assessment test action	22	add_assessmenttestaction
86	Can change assessment test action	22	change_assessmenttestaction
87	Can delete assessment test action	22	delete_assessmenttestaction
88	Can view assessment test action	22	view_assessmenttestaction
89	Can add assessment test user	23	add_assessmenttestuser
90	Can change assessment test user	23	change_assessmenttestuser
91	Can delete assessment test user	23	delete_assessmenttestuser
92	Can view assessment test user	23	view_assessmenttestuser
93	Can add success payment	24	add_successpayment
94	Can change success payment	24	change_successpayment
95	Can delete success payment	24	delete_successpayment
96	Can view success payment	24	view_successpayment
97	Can add referral	25	add_referral
98	Can change referral	25	change_referral
99	Can delete referral	25	delete_referral
100	Can view referral	25	view_referral
101	Can add referral payment	26	add_referralpayment
102	Can change referral payment	26	change_referralpayment
103	Can delete referral payment	26	delete_referralpayment
104	Can view referral payment	26	view_referralpayment
105	Can add paypal pending	27	add_paypalpending
106	Can change paypal pending	27	change_paypalpending
107	Can delete paypal pending	27	delete_paypalpending
108	Can view paypal pending	27	view_paypalpending
109	Can add tracking lead source	28	add_trackingleadsource
110	Can change tracking lead source	28	change_trackingleadsource
111	Can delete tracking lead source	28	delete_trackingleadsource
112	Can view tracking lead source	28	view_trackingleadsource
113	Can add quantity order	29	add_quantityorder
114	Can change quantity order	29	change_quantityorder
115	Can delete quantity order	29	delete_quantityorder
116	Can view quantity order	29	view_quantityorder
117	Can add free voucher ip limit	30	add_freevoucheriplimit
118	Can change free voucher ip limit	30	change_freevoucheriplimit
119	Can delete free voucher ip limit	30	delete_freevoucheriplimit
120	Can view free voucher ip limit	30	view_freevoucheriplimit
121	Can add free voucher phone limit	31	add_freevoucherphonelimit
122	Can change free voucher phone limit	31	change_freevoucherphonelimit
123	Can delete free voucher phone limit	31	delete_freevoucherphonelimit
124	Can view free voucher phone limit	31	view_freevoucherphonelimit
125	Can add chatbot lead	32	add_chatbotlead
126	Can change chatbot lead	32	change_chatbotlead
127	Can delete chatbot lead	32	delete_chatbotlead
128	Can view chatbot lead	32	view_chatbotlead
129	Can add vip waiting list	33	add_vipwaitinglist
130	Can change vip waiting list	33	change_vipwaitinglist
131	Can delete vip waiting list	33	delete_vipwaitinglist
132	Can view vip waiting list	33	view_vipwaitinglist
133	Can add campaign registration	34	add_campaignregistration
134	Can change campaign registration	34	change_campaignregistration
135	Can delete campaign registration	34	delete_campaignregistration
136	Can view campaign registration	34	view_campaignregistration
137	Can add campaign action type	35	add_campaignactiontype
138	Can change campaign action type	35	change_campaignactiontype
139	Can delete campaign action type	35	delete_campaignactiontype
140	Can view campaign action type	35	view_campaignactiontype
141	Can add affiliate tracking	36	add_affiliatetracking
142	Can change affiliate tracking	36	change_affiliatetracking
143	Can delete affiliate tracking	36	delete_affiliatetracking
144	Can view affiliate tracking	36	view_affiliatetracking
145	Can add order vat	37	add_ordervat
146	Can change order vat	37	change_ordervat
147	Can delete order vat	37	delete_ordervat
148	Can view order vat	37	view_ordervat
149	Can add campaign entry i ds	38	add_campaignentryids
150	Can change campaign entry i ds	38	change_campaignentryids
151	Can delete campaign entry i ds	38	delete_campaignentryids
152	Can view campaign entry i ds	38	view_campaignentryids
153	Can add fundiin order	39	add_fundiinorder
154	Can change fundiin order	39	change_fundiinorder
155	Can delete fundiin order	39	delete_fundiinorder
156	Can view fundiin order	39	view_fundiinorder
157	Can add subscription	40	add_subscription
158	Can change subscription	40	change_subscription
159	Can delete subscription	40	delete_subscription
160	Can view subscription	40	view_subscription
161	Can add paypal payment	41	add_paypalpayment
162	Can change paypal payment	41	change_paypalpayment
163	Can delete paypal payment	41	delete_paypalpayment
164	Can view paypal payment	41	view_paypalpayment
165	Can add paypal b2b order	42	add_paypalb2border
166	Can change paypal b2b order	42	change_paypalb2border
167	Can delete paypal b2b order	42	delete_paypalb2border
168	Can view paypal b2b order	42	view_paypalb2border
169	Can add coupon code fpt	43	add_couponcodefpt
170	Can change coupon code fpt	43	change_couponcodefpt
171	Can delete coupon code fpt	43	delete_couponcodefpt
172	Can view coupon code fpt	43	view_couponcodefpt
173	Can add mojo payment	44	add_mojopayment
174	Can change mojo payment	44	change_mojopayment
175	Can delete mojo payment	44	delete_mojopayment
176	Can view mojo payment	44	view_mojopayment
177	Can add xendit payment	45	add_xenditpayment
178	Can change xendit payment	45	change_xenditpayment
179	Can delete xendit payment	45	delete_xenditpayment
180	Can view xendit payment	45	view_xenditpayment
181	Can add html cache keys	46	add_htmlcachekeys
182	Can change html cache keys	46	change_htmlcachekeys
183	Can delete html cache keys	46	delete_htmlcachekeys
184	Can view html cache keys	46	view_htmlcachekeys
185	Can add test model	47	add_testmodel
186	Can change test model	47	change_testmodel
187	Can delete test model	47	delete_testmodel
188	Can view test model	47	view_testmodel
189	Can add external voucher tracking	48	add_externalvouchertracking
190	Can change external voucher tracking	48	change_externalvouchertracking
191	Can delete external voucher tracking	48	delete_externalvouchertracking
192	Can view external voucher tracking	48	view_externalvouchertracking
193	Can add influencer	49	add_influencer
194	Can change influencer	49	change_influencer
195	Can delete influencer	49	delete_influencer
196	Can view influencer	49	view_influencer
197	Can add membership price	50	add_membershipprice
198	Can change membership price	50	change_membershipprice
199	Can delete membership price	50	delete_membershipprice
200	Can view membership price	50	view_membershipprice
201	Can add partnership	51	add_partnership
202	Can change partnership	51	change_partnership
203	Can delete partnership	51	delete_partnership
204	Can view partnership	51	view_partnership
205	Can add page config	52	add_pageconfig
206	Can change page config	52	change_pageconfig
207	Can delete page config	52	delete_pageconfig
208	Can view page config	52	view_pageconfig
209	Can add configuration	53	add_configuration
210	Can change configuration	53	change_configuration
211	Can delete configuration	53	delete_configuration
212	Can view configuration	53	view_configuration
213	Can add revenue tracking sheet	54	add_revenuetrackingsheet
214	Can change revenue tracking sheet	54	change_revenuetrackingsheet
215	Can delete revenue tracking sheet	54	delete_revenuetrackingsheet
216	Can view revenue tracking sheet	54	view_revenuetrackingsheet
217	Can add discount code	55	add_discountcode
218	Can change discount code	55	change_discountcode
219	Can delete discount code	55	delete_discountcode
220	Can view discount code	55	view_discountcode
221	Can add unique discount code	56	add_uniquediscountcode
222	Can change unique discount code	56	change_uniquediscountcode
223	Can delete unique discount code	56	delete_uniquediscountcode
224	Can view unique discount code	56	view_uniquediscountcode
225	Can add discount code restriction	57	add_discountcoderestriction
226	Can change discount code restriction	57	change_discountcoderestriction
227	Can delete discount code restriction	57	delete_discountcoderestriction
228	Can view discount code restriction	57	view_discountcoderestriction
229	Can add gotit discount code	58	add_gotitdiscountcode
230	Can change gotit discount code	58	change_gotitdiscountcode
231	Can delete gotit discount code	58	delete_gotitdiscountcode
232	Can view gotit discount code	58	view_gotitdiscountcode
233	Can add payoo order	59	add_payooorder
234	Can change payoo order	59	change_payooorder
235	Can delete payoo order	59	delete_payooorder
236	Can view payoo order	59	view_payooorder
237	Can add mojo order	60	add_mojoorder
238	Can change mojo order	60	change_mojoorder
239	Can delete mojo order	60	delete_mojoorder
240	Can view mojo order	60	view_mojoorder
241	Can add momo order	61	add_momoorder
242	Can change momo order	61	change_momoorder
243	Can delete momo order	61	delete_momoorder
244	Can view momo order	61	view_momoorder
245	Can add payoo order2	62	add_payooorder2
246	Can change payoo order2	62	change_payooorder2
247	Can delete payoo order2	62	delete_payooorder2
248	Can view payoo order2	62	view_payooorder2
249	Can add paypal order	63	add_paypalorder
250	Can change paypal order	63	change_paypalorder
251	Can delete paypal order	63	delete_paypalorder
252	Can view paypal order	63	view_paypalorder
253	Can add xendit order	64	add_xenditorder
254	Can change xendit order	64	change_xenditorder
255	Can delete xendit order	64	delete_xenditorder
256	Can view xendit order	64	view_xenditorder
257	Can add stripe onetime order	65	add_stripeonetimeorder
258	Can change stripe onetime order	65	change_stripeonetimeorder
259	Can delete stripe onetime order	65	delete_stripeonetimeorder
260	Can view stripe onetime order	65	view_stripeonetimeorder
261	Can add stripe sub order	66	add_stripesuborder
262	Can change stripe sub order	66	change_stripesuborder
263	Can delete stripe sub order	66	delete_stripesuborder
264	Can view stripe sub order	66	view_stripesuborder
265	Can add shopee order	67	add_shopeeorder
266	Can change shopee order	67	change_shopeeorder
267	Can delete shopee order	67	delete_shopeeorder
268	Can view shopee order	67	view_shopeeorder
269	Can add association	68	add_association
270	Can change association	68	change_association
271	Can delete association	68	delete_association
272	Can view association	68	view_association
273	Can add code	69	add_code
274	Can change code	69	change_code
275	Can delete code	69	delete_code
276	Can view code	69	view_code
277	Can add nonce	70	add_nonce
278	Can change nonce	70	change_nonce
279	Can delete nonce	70	delete_nonce
280	Can view nonce	70	view_nonce
281	Can add user social auth	71	add_usersocialauth
282	Can change user social auth	71	change_usersocialauth
283	Can delete user social auth	71	delete_usersocialauth
284	Can view user social auth	71	view_usersocialauth
285	Can add partial	72	add_partial
286	Can change partial	72	change_partial
287	Can delete partial	72	delete_partial
288	Can view partial	72	view_partial
298	Can add leads fake history	100	add_leadsfakehistory
299	Can change leads fake history	100	change_leadsfakehistory
300	Can delete leads fake history	100	delete_leadsfakehistory
301	Can view leads fake history	100	view_leadsfakehistory
302	Can add leads global history	101	add_leadsglobalhistory
303	Can change leads global history	101	change_leadsglobalhistory
304	Can delete leads global history	101	delete_leadsglobalhistory
305	Can view leads global history	101	view_leadsglobalhistory
306	Can add leads history	102	add_leadshistory
307	Can change leads history	102	change_leadshistory
308	Can delete leads history	102	delete_leadshistory
309	Can view leads history	102	view_leadshistory
310	Can add campaign k12 entry i ds	103	add_campaignk12entryids
311	Can change campaign k12 entry i ds	103	change_campaignk12entryids
312	Can delete campaign k12 entry i ds	103	delete_campaignk12entryids
313	Can view campaign k12 entry i ds	103	view_campaignk12entryids
314	Can add campaign k12 registration	104	add_campaignk12registration
315	Can change campaign k12 registration	104	change_campaignk12registration
316	Can delete campaign k12 registration	104	delete_campaignk12registration
317	Can view campaign k12 registration	104	view_campaignk12registration
318	Can add yola activation code	105	add_yolaactivationcode
319	Can change yola activation code	105	change_yolaactivationcode
320	Can delete yola activation code	105	delete_yolaactivationcode
321	Can view yola activation code	105	view_yolaactivationcode
322	Can add hub spot form	106	add_hubspotform
323	Can change hub spot form	106	change_hubspotform
324	Can delete hub spot form	106	delete_hubspotform
325	Can view hub spot form	106	view_hubspotform
326	Can add hub spot job	107	add_hubspotjob
327	Can change hub spot job	107	change_hubspotjob
328	Can delete hub spot job	107	delete_hubspotjob
329	Can view hub spot job	107	view_hubspotjob
330	Can add paypal unverified	108	add_paypalunverified
331	Can change paypal unverified	108	change_paypalunverified
332	Can delete paypal unverified	108	delete_paypalunverified
333	Can view paypal unverified	108	view_paypalunverified
334	Can add access trade cpql model	109	add_accesstradecpqlmodel
335	Can change access trade cpql model	109	change_accesstradecpqlmodel
336	Can delete access trade cpql model	109	delete_accesstradecpqlmodel
337	Can view access trade cpql model	109	view_accesstradecpqlmodel
338	Can add access trade cpql model history	110	add_accesstradecpqlmodelhistory
339	Can change access trade cpql model history	110	change_accesstradecpqlmodelhistory
340	Can delete access trade cpql model history	110	delete_accesstradecpqlmodelhistory
341	Can view access trade cpql model history	110	view_accesstradecpqlmodelhistory
342	Can add db gsheet	111	add_dbgsheet
343	Can change db gsheet	111	change_dbgsheet
344	Can delete db gsheet	111	delete_dbgsheet
345	Can view db gsheet	111	view_dbgsheet
346	Can add cost	112	add_cost
347	Can change cost	112	change_cost
348	Can delete cost	112	delete_cost
349	Can view cost	112	view_cost
350	Can add partnership new	113	add_partnershipnew
351	Can change partnership new	113	change_partnershipnew
352	Can delete partnership new	113	delete_partnershipnew
353	Can view partnership new	113	view_partnershipnew
354	Can add admin ip	114	add_adminip
355	Can change admin ip	114	change_adminip
356	Can delete admin ip	114	delete_adminip
357	Can view admin ip	114	view_adminip
358	Can add basic product	115	add_basicproduct
359	Can change basic product	115	change_basicproduct
360	Can delete basic product	115	delete_basicproduct
361	Can view basic product	115	view_basicproduct
362	Can add basic product type	116	add_basicproducttype
363	Can change basic product type	116	change_basicproducttype
364	Can delete basic product type	116	delete_basicproducttype
365	Can view basic product type	116	view_basicproducttype
366	Can add combo	117	add_combo
367	Can change combo	117	change_combo
368	Can delete combo	117	delete_combo
369	Can view combo	117	view_combo
370	Can add sodexot discount code	118	add_sodexotdiscountcode
371	Can change sodexot discount code	118	change_sodexotdiscountcode
372	Can delete sodexot discount code	118	delete_sodexotdiscountcode
373	Can view sodexot discount code	118	view_sodexotdiscountcode
374	Can add paypal vietnam order	119	add_paypalvietnamorder
375	Can change paypal vietnam order	119	change_paypalvietnamorder
376	Can delete paypal vietnam order	119	delete_paypalvietnamorder
377	Can view paypal vietnam order	119	view_paypalvietnamorder
378	Can add my2 p2c vietnam order	120	add_my2p2cvietnamorder
379	Can change my2 p2c vietnam order	120	change_my2p2cvietnamorder
380	Can delete my2 p2c vietnam order	120	delete_my2p2cvietnamorder
381	Can view my2 p2c vietnam order	120	view_my2p2cvietnamorder
382	Can add vietnam order	121	add_vietnamorder
383	Can change vietnam order	121	change_vietnamorder
384	Can delete vietnam order	121	delete_vietnamorder
385	Can view vietnam order	121	view_vietnamorder
386	Can add my2 p2c indo order	122	add_my2p2cindoorder
387	Can change my2 p2c indo order	122	change_my2p2cindoorder
388	Can delete my2 p2c indo order	122	delete_my2p2cindoorder
389	Can view my2 p2c indo order	122	view_my2p2cindoorder
390	Can add paypal taiwan order	123	add_paypaltaiwanorder
391	Can change paypal taiwan order	123	change_paypaltaiwanorder
392	Can delete paypal taiwan order	123	delete_paypaltaiwanorder
393	Can view paypal taiwan order	123	view_paypaltaiwanorder
394	Can add paypal indo order	124	add_paypalindoorder
395	Can change paypal indo order	124	change_paypalindoorder
396	Can delete paypal indo order	124	delete_paypalindoorder
397	Can view paypal indo order	124	view_paypalindoorder
398	Can add page config	125	add_pageconfig
399	Can change page config	125	change_pageconfig
400	Can delete page config	125	delete_pageconfig
401	Can view page config	125	view_pageconfig
402	Can add log event	126	add_logevent
403	Can change log event	126	change_logevent
404	Can delete log event	126	delete_logevent
405	Can view log event	126	view_logevent
\.


--
-- Data for Name: auth_user; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.auth_user (id, password, last_login, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined) FROM stdin;
\.


--
-- Data for Name: auth_user_groups; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.auth_user_groups (id, user_id, group_id) FROM stdin;
\.


--
-- Data for Name: auth_user_user_permissions; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.auth_user_user_permissions (id, user_id, permission_id) FROM stdin;
\.


--
-- Data for Name: combo_basicproduct; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.combo_basicproduct (id, product_code, product_name, product_type, created, updated) FROM stdin;
1	lifetime_membership	Khóa học nói tiếng Anh ELSA không giới hạn	elsa_activation_code	2024-02-06 04:35:49.764464+00	2024-02-06 04:35:49.76452+00
2	two_years_credit	Khóa học nói tiếng Anh ELSA 2 năm	elsa_activation_code	2024-02-06 04:35:49.775286+00	2024-02-06 04:35:49.775302+00
3	one_year_credit	Khóa học nói tiếng Anh ELSA 1 năm	elsa_activation_code	2024-02-06 04:35:49.777499+00	2024-02-06 04:35:49.777511+00
4	six_months_credit	Khóa học nói tiếng Anh ELSA 6 tháng	elsa_activation_code	2024-02-06 04:35:49.778003+00	2024-02-06 04:35:49.778013+00
5	three_months_credit	Khóa học nói tiếng Anh ELSA 3 tháng	elsa_activation_code	2024-02-06 04:35:49.778613+00	2024-02-06 04:35:49.778623+00
6	one_month_credit	Khóa học nói tiếng Anh ELSA 1 tháng	elsa_activation_code	2024-02-06 04:35:49.77926+00	2024-02-06 04:35:49.779271+00
7	oxford_all_books	Oxford All books	elsa_activation_code	2024-02-06 04:35:49.779882+00	2024-02-06 04:35:49.779894+00
8	oxford_advanced	Book 6 - Oxford Advanced	elsa_activation_code	2024-02-06 04:35:49.780399+00	2024-02-06 04:35:49.78041+00
9	oxford_upper_intermediate	Book 5 - Oxford Upper-Intermediate	elsa_activation_code	2024-02-06 04:35:49.780871+00	2024-02-06 04:35:49.780881+00
10	oxford_intermediate	Book 4 - Oxford Intermediate	elsa_activation_code	2024-02-06 04:35:49.781341+00	2024-02-06 04:35:49.78135+00
11	oxford_pre_intermediate	Book 3 - Oxford Pre-Intermediate	elsa_activation_code	2024-02-06 04:35:49.781761+00	2024-02-06 04:35:49.78177+00
12	oxford_starter	Book 1 - Oxford Starter	elsa_activation_code	2024-02-06 04:35:49.782228+00	2024-02-06 04:35:49.782238+00
13	oxford_elementary	Book 2 - Oxford Elementary	elsa_activation_code	2024-02-06 04:35:49.78269+00	2024-02-06 04:35:49.782699+00
14	K12_BOOK_1	BOOK 1 - Tiếng Anh English Discovery 1	elsa_activation_code	2024-02-06 04:35:49.783148+00	2024-02-06 04:35:49.783157+00
15	K12_BOOK_2	BOOK 2 - Tiếng Anh English Discovery 2	elsa_activation_code	2024-02-06 04:35:49.783559+00	2024-02-06 04:35:49.783568+00
16	K12_BOOK_3	BOOK 3 - Tiếng Anh English Discovery 3	elsa_activation_code	2024-02-06 04:35:49.784+00	2024-02-06 04:35:49.784009+00
17	K12_BOOK_6	BOOK 6 - Tiếng Anh English Discovery 6	elsa_activation_code	2024-02-06 04:35:49.784464+00	2024-02-06 04:35:49.784472+00
18	K12_BOOK_7	BOOK 7 - Tiếng Anh English Discovery 7	elsa_activation_code	2024-02-06 04:35:49.784871+00	2024-02-06 04:35:49.78488+00
19	K12_BOOK_10	BOOK 10 - Tiếng Anh English Discovery 10	elsa_activation_code	2024-02-06 04:35:49.785285+00	2024-02-06 04:35:49.785294+00
\.


--
-- Data for Name: combo_basicproducttype; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.combo_basicproducttype (id, "ProductType") FROM stdin;
\.


--
-- Data for Name: combo_combo; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.combo_combo (id, combo_name, data, active, effective, expire, created, updated, combo_currency, combo_prefix, allow_discount) FROM stdin;
\.


--
-- Data for Name: configuration_adminip; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.configuration_adminip (id, ip, who, created, updated) FROM stdin;
\.


--
-- Data for Name: configuration_configuration; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.configuration_configuration (id, name, info, created, updated) FROM stdin;
1	global	{"app": {"rating_point": "4.5", "number_of_users": "7000000", "number_of_lessons": "1500", "number_of_rating_users": "71k", "number_of_users_format": "7,000,000", "number_of_lessons_format": "3,000"}}	2022-04-12 03:49:10.034567+00	2022-04-12 03:49:10.034584+00
\.


--
-- Data for Name: configuration_revenuetrackingsheet; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.configuration_revenuetrackingsheet (id, year, sheet_id, created, updated) FROM stdin;
1	2021	1ghu9RqtHvMCjxqa7P-iTZffqGa6qjLi9ybnKTHyJ-R4	2022-04-12 03:49:10.111003+00	2022-04-12 03:49:10.111022+00
2	2022	1ghu9RqtHvMCjxqa7P-iTZffqGa6qjLi9ybnKTHyJ-R4	2022-04-12 03:49:10.119225+00	2022-04-12 03:49:10.119243+00
3	2024	1ghu9RqtHvMCjxqa7P-iTZffqGa6qjLi9ybnKTHyJ-R4	2024-02-06 04:35:49.955984+00	2024-02-06 04:35:49.956007+00
\.


--
-- Data for Name: dhl_shipment; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.dhl_shipment (dhl_id, delivery_status, remitted, fpt_sms_order_id, delivery_message, partner, created, last_modified) FROM stdin;
\.


--
-- Data for Name: dhl_token; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.dhl_token (id, access_token, created, updated) FROM stdin;
\.


--
-- Data for Name: discount_discountcode; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.discount_discountcode (code, currency, prefix, one_month_percent, three_month_percent, six_months_percent, one_year_percent, lifetime_percent, one_month_money, three_month_money, six_months_money, one_year_money, lifetime_money, effective, expire, created, last_modified, allow_methods, not_allow_methods, applied, quantity, message, lead_source, "unique", is_base_price, two_years_money, two_years_percent, one_month_bogo, three_months_bogo, six_months_bogo, one_year_bogo, two_years_bogo, lifetime_bogo, oxford_advanced_money, oxford_advanced_percent, oxford_all_books_money, oxford_all_books_percent, oxford_elementary_money, oxford_elementary_percent, oxford_intermediate_money, oxford_intermediate_percent, oxford_pre_intermediate_money, oxford_pre_intermediate_percent, oxford_starter_money, oxford_starter_percent, oxford_upper_intermediate_money, oxford_upper_intermediate_percent, book_2_lifetime_toefl_hpc_money, book_2_lifetime_toefl_hpc_percent, book_3_lifetime_ready_ielts_hpc_money, book_3_lifetime_ready_ielts_hpc_percent, book_4_lifetime_speaking_ielts_hpc_money, book_4_lifetime_speaking_ielts_hpc_percent, hpc_all_books_money, hpc_all_books_percent, book_1_lifetime_toeic_hpc_money, book_1_lifetime_toeic_hpc_percent, lifetime_sa_money, lifetime_sa_percent, one_month_sa_money, one_month_sa_percent, one_year_sa_money, one_year_sa_percent, six_months_sa_money, six_months_sa_percent, three_month_sa_money, three_month_sa_percent, two_years_sa_money, two_years_sa_percent, one_month_premium_money, one_month_premium_percent, one_year_premium_money, one_year_premium_percent, three_months_premium_money, three_months_premium_percent, lifetime_membership_ai_role_play_sa_money, lifetime_membership_ai_role_play_sa_percent, combo_ielts_band_6_7_9_money, combo_ielts_band_6_7_9_percent) FROM stdin;
\.


--
-- Data for Name: discount_discountcoderestriction; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.discount_discountcoderestriction (id, code, allow) FROM stdin;
\.


--
-- Data for Name: discount_gotitdiscountcode; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.discount_gotitdiscountcode (id, code, user_id, used, "using", apply_times, flag, created, last_modified) FROM stdin;
\.


--
-- Data for Name: discount_sodexotdiscountcode; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.discount_sodexotdiscountcode (id, code, user_id, used, "using", apply_times, flag, created, last_modified) FROM stdin;
\.


--
-- Data for Name: discount_uniquediscountcode; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.discount_uniquediscountcode (unique_code, discount_code, used, "using", flag, method, membership, price, prefix, lead_source, created, last_modified, apply_times, input_code) FROM stdin;
\.


--
-- Data for Name: django_admin_log; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.django_admin_log (id, action_time, object_id, object_repr, action_flag, change_message, content_type_id, user_id) FROM stdin;
\.


--
-- Data for Name: django_content_type; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.django_content_type (id, app_label, model) FROM stdin;
1	admin	logentry
2	auth	permission
3	auth	group
4	auth	user
5	contenttypes	contenttype
6	sessions	session
7	zohoelsa	token
8	zohoelsa	leads
9	zohoelsa	leadsfake
10	zohoelsa	leadsglobal
11	dhl	shipment
12	dhl	token
13	api	codid
14	api	raffle
15	api	lcdistrictmodel
16	api	lcprovincemodel
17	api	lcwardmodel
18	api	freevoucher
19	api	freevoucherall
20	api	gsheet
21	api	voucher
22	api	assessmenttestaction
23	api	assessmenttestuser
24	api	successpayment
25	api	referral
26	api	referralpayment
27	api	paypalpending
28	api	trackingleadsource
29	api	quantityorder
30	api	freevoucheriplimit
31	api	freevoucherphonelimit
32	api	chatbotlead
33	api	vipwaitinglist
34	api	campaignregistration
35	api	campaignactiontype
36	api	affiliatetracking
37	api	ordervat
38	api	campaignentryids
39	api	fundiinorder
40	api	subscription
41	api	paypalpayment
42	api	paypalb2border
43	api	couponcodefpt
44	api	mojopayment
45	api	xenditpayment
46	api	htmlcachekeys
47	api	testmodel
48	api	externalvouchertracking
49	influencers	influencer
50	influencers	membershipprice
51	influencers	partnership
52	growth	pageconfig
53	configuration	configuration
54	configuration	revenuetrackingsheet
55	discount	discountcode
56	discount	uniquediscountcode
57	discount	discountcoderestriction
58	discount	gotitdiscountcode
59	payoo	payooorder
60	payoo	mojoorder
61	payoo	momoorder
62	payoo	payooorder2
63	payoo	paypalorder
64	payoo	xenditorder
65	payoo	stripeonetimeorder
66	payoo	stripesuborder
67	payoo	shopeeorder
68	social_django	association
69	social_django	code
70	social_django	nonce
71	social_django	usersocialauth
72	social_django	partial
100	zohoelsa	leadsfakehistory
101	zohoelsa	leadsglobalhistory
102	zohoelsa	leadshistory
103	api	campaignk12entryids
104	api	campaignk12registration
105	api	yolaactivationcode
106	api	hubspotform
107	api	hubspotjob
108	api	paypalunverified
109	api	accesstradecpqlmodel
110	api	accesstradecpqlmodelhistory
111	api	dbgsheet
112	influencers	cost
113	influencers	partnershipnew
114	configuration	adminip
115	combo	basicproduct
116	combo	basicproducttype
117	combo	combo
118	discount	sodexotdiscountcode
119	payoo	paypalvietnamorder
120	payoo	my2p2cvietnamorder
121	payoo	vietnamorder
122	payoo	my2p2cindoorder
123	payoo	paypaltaiwanorder
124	payoo	paypalindoorder
125	speech_analyzer	pageconfig
126	logs	logevent
\.


--
-- Data for Name: django_migrations; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.django_migrations (id, app, name, applied) FROM stdin;
1	contenttypes	0001_initial	2022-04-12 03:49:06.732677+00
2	auth	0001_initial	2022-04-12 03:49:06.899995+00
3	admin	0001_initial	2022-04-12 03:49:07.111315+00
4	admin	0002_logentry_remove_auto_add	2022-04-12 03:49:07.145661+00
5	admin	0003_logentry_add_action_flag_choices	2022-04-12 03:49:07.155211+00
6	api	0001_initial	2022-04-12 03:49:07.223727+00
7	api	0002_auto_20200115_0437	2022-04-12 03:49:07.238579+00
8	api	0003_chatfuelmodel_email	2022-04-12 03:49:07.244261+00
9	api	0003_auto_20200211_0148	2022-04-12 03:49:07.248194+00
10	api	0004_merge_20200211_0411	2022-04-12 03:49:07.251193+00
11	api	0005_auto_20200310_1027	2022-04-12 03:49:07.354175+00
12	api	0006_freevoucher	2022-04-12 03:49:07.380071+00
13	api	0007_auto_20200321_1424	2022-04-12 03:49:07.399987+00
14	api	0008_auto_20200322_0846	2022-04-12 03:49:07.41945+00
15	api	0009_auto_20200322_1329	2022-04-12 03:49:07.471474+00
16	api	0010_auto_20200327_0857	2022-04-12 03:49:07.484166+00
17	api	0011_auto_20200409_0807	2022-04-12 03:49:07.494761+00
18	api	0012_gsheet	2022-04-12 03:49:07.537048+00
19	api	0013_gsheet_email	2022-04-12 03:49:07.543228+00
20	api	0014_voucher	2022-04-12 03:49:07.566982+00
21	api	0015_chatfuelmodel_plugin	2022-04-12 03:49:07.577442+00
22	api	0016_auto_20200423_0915	2022-04-12 03:49:07.591637+00
23	api	0017_auto_20200423_0917	2022-04-12 03:49:07.604206+00
24	api	0018_auto_20200423_0929	2022-04-12 03:49:07.630528+00
25	api	0019_youth_youthprovince	2022-04-12 03:49:07.708911+00
26	api	0020_auto_20200617_0726	2022-04-12 03:49:07.764539+00
27	api	0021_youthnotregister	2022-04-12 03:49:07.825994+00
28	api	0022_auto_20200618_0604	2022-04-12 03:49:07.960244+00
29	api	0023_auto_20200618_0611	2022-04-12 03:49:08.033037+00
30	api	0024_auto_20200618_0641	2022-04-12 03:49:08.12028+00
31	api	0025_auto_20200619_0329	2022-04-12 03:49:08.149411+00
32	api	0026_auto_20200619_0808	2022-04-12 03:49:08.166277+00
33	api	0027_auto_20200623_0826	2022-04-12 03:49:08.181738+00
34	api	0028_auto_20200623_0917	2022-04-12 03:49:08.208928+00
35	api	0029_auto_20200703_0755	2022-04-12 03:49:08.258231+00
36	api	0030_auto_20200707_1457	2022-04-12 03:49:08.285626+00
37	api	0031_assessmenttestaction_assessmenttestuser	2022-04-12 03:49:08.341816+00
38	api	0032_auto_20200714_0946	2022-04-12 03:49:08.37678+00
39	api	0033_auto_20200714_1234	2022-04-12 03:49:08.382121+00
40	api	0034_successpayment	2022-04-12 03:49:08.40832+00
41	api	0035_auto_20200723_1325	2022-04-12 03:49:08.426113+00
42	api	0036_referral	2022-04-12 03:49:08.460974+00
43	api	0037_auto_20200728_0539	2022-04-12 03:49:08.478261+00
44	api	0038_auto_20200728_1031	2022-04-12 03:49:08.486928+00
45	api	0039_referralpayment	2022-04-12 03:49:08.519401+00
46	api	0040_auto_20200729_0756	2022-04-12 03:49:08.539183+00
47	api	0041_paypalpending	2022-04-12 03:49:08.568692+00
48	api	0042_trackingleadsource	2022-04-12 03:49:08.607764+00
49	api	0043_quantityorder	2022-04-12 03:49:08.635461+00
50	api	0044_auto_20201014_0841	2022-04-12 03:49:08.680946+00
51	api	0045_auto_20201016_0017	2022-04-12 03:49:08.718411+00
52	api	0046_auto_20201028_0253	2022-04-12 03:49:08.728375+00
53	api	0047_chatbotlead	2022-04-12 03:49:08.768485+00
54	api	0048_auto_20201105_1338	2022-04-12 03:49:08.785753+00
55	api	0049_auto_20201127_1257	2022-04-12 03:49:08.838715+00
56	api	0050_vipwaitinglist_lang	2022-04-12 03:49:08.861502+00
57	api	0051_vipwaitinglist_order	2022-04-12 03:49:08.868551+00
58	api	0052_campaignactiontype_campaignregistration	2022-04-12 03:49:08.933177+00
59	api	0053_affiliatetracking	2022-04-12 03:49:08.98482+00
60	api	0054_ordervat	2022-04-12 03:49:09.015761+00
61	api	0054_campaignentryids	2022-04-12 03:49:09.050064+00
62	api	0055_merge_20210104_0333	2022-04-12 03:49:09.066469+00
63	api	0056_auto_20210111_1025	2022-04-12 03:49:09.077047+00
64	api	0057_auto_20210225_1715	2022-04-12 03:49:09.136325+00
65	api	0058_auto_20210226_0503	2022-04-12 03:49:09.222309+00
66	api	0059_auto_20210226_0842	2022-04-12 03:49:09.363465+00
67	api	0060_auto_20210305_1316	2022-04-12 03:49:09.406765+00
68	api	0061_paypalb2border	2022-04-12 03:49:09.451954+00
69	api	0062_couponcodefpt	2022-04-12 03:49:09.481933+00
70	api	0063_auto_20210324_1127	2022-04-12 03:49:09.499949+00
71	api	0064_couponcodefpt_type_code	2022-04-12 03:49:09.50569+00
72	api	0065_couponcodefpt_flag	2022-04-12 03:49:09.512234+00
73	api	0066_auto_20210326_0916	2022-04-12 03:49:09.524123+00
74	api	0067_auto_20210415_0927	2022-04-12 03:49:09.569857+00
75	api	0068_auto_20210512_0151	2022-04-12 03:49:09.580608+00
76	api	0069_auto_20210527_0843	2022-04-12 03:49:09.625752+00
77	api	0070_auto_20210719_0727	2022-04-12 03:49:09.636795+00
78	api	0071_auto_20210908_0933	2022-04-12 03:49:09.642939+00
79	api	0072_auto_20211011_0922	2022-04-12 03:49:09.68221+00
80	api	0073_auto_20211013_1106	2022-04-12 03:49:09.699207+00
81	api	0074_subscription_tx	2022-04-12 03:49:09.705762+00
82	api	0075_testmodel	2022-04-12 03:49:09.736404+00
83	api	0076_externalvouchertracking	2022-04-12 03:49:09.766235+00
84	contenttypes	0002_remove_content_type_name	2022-04-12 03:49:09.811302+00
85	auth	0002_alter_permission_name_max_length	2022-04-12 03:49:09.81829+00
86	auth	0003_alter_user_email_max_length	2022-04-12 03:49:09.828687+00
87	auth	0004_alter_user_username_opts	2022-04-12 03:49:09.840564+00
88	auth	0005_alter_user_last_login_null	2022-04-12 03:49:09.852525+00
89	auth	0006_require_contenttypes_0002	2022-04-12 03:49:09.856531+00
90	auth	0007_alter_validators_add_error_messages	2022-04-12 03:49:09.86669+00
91	auth	0008_alter_user_username_max_length	2022-04-12 03:49:09.889824+00
92	auth	0009_alter_user_last_name_max_length	2022-04-12 03:49:09.903211+00
93	auth	0010_alter_group_name_max_length	2022-04-12 03:49:09.914316+00
94	auth	0011_update_proxy_permissions	2022-04-12 03:49:09.946544+00
95	configuration	0001_initial	2022-04-12 03:49:09.995003+00
96	configuration	0002_auto_20211207_0748	2022-04-12 03:49:10.052482+00
97	configuration	0003_revenuetrackingsheet	2022-04-12 03:49:10.120788+00
98	dhl	0001_initial	2022-04-12 03:49:10.169535+00
99	dhl	0002_shipment_fpt_sms_order_id	2022-04-12 03:49:10.194903+00
100	dhl	0003_auto_20191217_0606	2022-04-12 03:49:10.223838+00
101	dhl	0004_auto_20191219_0449	2022-04-12 03:49:10.235894+00
102	dhl	0005_auto_20200611_0949	2022-04-12 03:49:10.272156+00
103	dhl	0006_auto_20210226_0442	2022-04-12 03:49:10.296733+00
104	discount	0001_initial	2022-04-12 03:49:10.325945+00
105	discount	0002_auto_20191209_1017	2022-04-12 03:49:10.355613+00
106	discount	0003_auto_20191217_0850	2022-04-12 03:49:10.374835+00
107	discount	0004_auto_20191217_0856	2022-04-12 03:49:10.385185+00
108	discount	0005_auto_20191231_0753	2022-04-12 03:49:10.398687+00
109	discount	0006_discountcode_message	2022-04-12 03:49:10.405341+00
110	discount	0007_discountcode_lead_source	2022-04-12 03:49:10.412825+00
111	discount	0008_auto_20200102_0720	2022-04-12 03:49:10.424153+00
112	discount	0009_uniquediscountcode	2022-04-12 03:49:10.440669+00
113	discount	0010_discountcode_unique	2022-04-12 03:49:10.456057+00
114	discount	0011_uniquediscountcode_apply_times	2022-04-12 03:49:10.463545+00
115	discount	0012_discountcode_is_base_price	2022-04-12 03:49:10.471797+00
116	discount	0013_auto_20200611_0946	2022-04-12 03:49:10.507832+00
117	discount	0014_auto_20200915_1129	2022-04-12 03:49:10.535802+00
118	discount	0015_discountcoderestriction	2022-04-12 03:49:10.582328+00
119	discount	0016_auto_20210121_0347	2022-04-12 03:49:10.629961+00
120	discount	0017_auto_20210226_0442	2022-04-12 03:49:10.662224+00
121	discount	0018_auto_20210707_1038	2022-04-12 03:49:10.706644+00
122	discount	0019_auto_20210813_0438	2022-04-12 03:49:10.81128+00
123	discount	0020_auto_20210813_0637	2022-04-12 03:49:10.822141+00
124	discount	0021_auto_20210813_0717	2022-04-12 03:49:10.832942+00
125	discount	0022_uniquediscountcode_input_code	2022-04-12 03:49:10.841836+00
126	discount	0023_auto_20211109_0630	2022-04-12 03:49:10.857292+00
127	discount	0024_auto_20211129_0559	2022-04-12 03:49:10.90455+00
128	discount	0025_auto_20220224_1553	2022-04-12 03:49:10.977959+00
129	discount	0026_auto_20220303_0839	2022-04-12 03:49:11.02814+00
130	growth	0001_initial	2022-04-12 03:50:20.957139+00
131	influencers	0001_initial	2022-04-12 03:50:21.012288+00
132	influencers	0002_influencer_template	2022-04-12 03:50:21.030255+00
133	influencers	0003_influencer_active	2022-04-12 03:50:21.043905+00
134	influencers	0004_auto_20200204_0501	2022-04-12 03:50:21.053861+00
135	influencers	0005_auto_20200611_0946	2022-04-12 03:50:21.124006+00
136	influencers	0006_membershipprice_data	2022-04-12 03:50:21.151805+00
137	influencers	0007_influencer_extra_info	2022-04-12 03:50:21.159003+00
138	influencers	0008_auto_20200915_1129	2022-04-12 03:50:21.166818+00
139	influencers	0009_auto_20200925_0503	2022-04-12 03:50:21.19036+00
140	influencers	0010_influencer_promotion	2022-04-12 03:50:21.200353+00
141	influencers	0011_auto_20201028_0253	2022-04-12 03:50:21.210609+00
142	influencers	0012_auto_20201028_0431	2022-04-12 03:50:21.222513+00
143	influencers	0013_auto_20201104_1119	2022-04-12 03:50:21.246309+00
144	influencers	0014_auto_20210310_0312	2022-04-12 03:50:21.257089+00
145	influencers	0015_auto_20210803_0719	2022-04-12 03:50:21.276124+00
146	influencers	0016_influencer_inactive_redirect_link	2022-04-12 03:50:21.284651+00
147	influencers	0017_partnership	2022-04-12 03:50:21.323091+00
148	influencers	0018_partnership_hubspot_resp	2022-04-12 03:50:21.333545+00
149	payoo	0001_initial	2022-04-12 03:50:21.410769+00
150	payoo	0002_auto_20200223_1542	2022-04-12 03:50:21.443719+00
151	payoo	0003_auto_20200321_1424	2022-04-12 03:50:21.484244+00
152	payoo	0004_auto_20210415_0644	2022-04-12 03:50:21.621053+00
153	payoo	0005_xenditorder	2022-04-12 03:50:21.683018+00
154	payoo	0006_stripeonetimeorder_stripesuborder	2022-04-12 03:50:21.752942+00
155	payoo	0007_shopeeorder	2022-04-12 03:50:21.79339+00
156	sessions	0001_initial	2022-04-12 03:50:21.82934+00
157	default	0001_initial	2022-04-12 03:50:22.005536+00
158	social_auth	0001_initial	2022-04-12 03:50:22.007365+00
159	default	0002_add_related_name	2022-04-12 03:50:22.077546+00
160	social_auth	0002_add_related_name	2022-04-12 03:50:22.078723+00
161	default	0003_alter_email_max_length	2022-04-12 03:50:22.088255+00
162	social_auth	0003_alter_email_max_length	2022-04-12 03:50:22.090433+00
163	default	0004_auto_20160423_0400	2022-04-12 03:50:22.106461+00
164	social_auth	0004_auto_20160423_0400	2022-04-12 03:50:22.107664+00
165	social_auth	0005_auto_20160727_2333	2022-04-12 03:50:22.123713+00
166	social_django	0006_partial	2022-04-12 03:50:22.163711+00
167	social_django	0007_code_timestamp	2022-04-12 03:50:22.187997+00
168	social_django	0008_partial_timestamp	2022-04-12 03:50:22.206595+00
169	social_django	0009_auto_20191118_0520	2022-04-12 03:50:22.243423+00
170	social_django	0010_uid_db_index	2022-04-12 03:50:22.282836+00
171	zohoelsa	0001_initial	2022-04-12 03:50:22.314673+00
172	zohoelsa	0002_leads	2022-04-12 03:50:22.356409+00
173	zohoelsa	0003_leads_deal_id	2022-04-12 03:50:22.366212+00
174	zohoelsa	0003_auto_20191020_1506	2022-04-12 03:50:22.380734+00
175	zohoelsa	0004_merge_20191105_0646	2022-04-12 03:50:22.384372+00
176	zohoelsa	0005_leads_discount_code	2022-04-12 03:50:22.394192+00
177	zohoelsa	0006_auto_20200114_0413	2022-04-12 03:50:22.406651+00
178	zohoelsa	0007_leads_extra_col	2022-04-12 03:50:22.417244+00
179	zohoelsa	0008_leadsfake	2022-04-12 03:50:22.462861+00
180	zohoelsa	0009_auto_20200321_1433	2022-04-12 03:50:22.496014+00
181	zohoelsa	0010_leadsfake_flag	2022-04-12 03:50:22.509009+00
182	zohoelsa	0011_leadsglobal	2022-04-12 03:50:22.55241+00
183	zohoelsa	0012_auto_20200629_0617	2022-04-12 03:50:22.651898+00
184	zohoelsa	0013_leadsglobal_gclid_field	2022-04-12 03:50:22.66001+00
185	zohoelsa	0014_auto_20200629_0727	2022-04-12 03:50:22.673169+00
186	zohoelsa	0015_auto_20200629_0803	2022-04-12 03:50:22.720176+00
187	zohoelsa	0016_auto_20200703_0721	2022-04-12 03:50:22.782652+00
188	zohoelsa	0017_auto_20200703_0743	2022-04-12 03:50:22.867857+00
189	zohoelsa	0018_auto_20201016_0554	2022-04-12 03:50:22.916714+00
190	zohoelsa	0019_auto_20211013_1105	2022-04-12 03:50:22.924131+00
191	social_django	0003_alter_email_max_length	2022-04-12 03:50:22.929589+00
192	social_django	0004_auto_20160423_0400	2022-04-12 03:50:22.932616+00
193	social_django	0001_initial	2022-04-12 03:50:22.934724+00
194	social_django	0005_auto_20160727_2333	2022-04-12 03:50:22.937073+00
195	social_django	0002_add_related_name	2022-04-12 03:50:22.940472+00
196	api	0077_auto_20220513_0740	2024-02-06 04:35:49.032932+00
197	api	0078_campaignk12registration_deal_name	2024-02-06 04:35:49.045841+00
198	api	0079_campaignk12entryids_order_entry	2024-02-06 04:35:49.066099+00
199	api	0080_auto_20220620_0942	2024-02-06 04:35:49.145002+00
200	api	0081_auto_20220714_1354	2024-02-06 04:35:49.202612+00
201	api	0082_hubspotform_hubspotjob	2024-02-06 04:35:49.261945+00
202	api	0083_auto_20220921_0952	2024-02-06 04:35:49.400466+00
203	api	0084_accesstradecpqlmodel_accesstradecpqlmodelhistory	2024-02-06 04:35:49.486904+00
204	api	0085_auto_20221117_1300	2024-02-06 04:35:49.499186+00
205	api	0086_dbgsheet	2024-02-06 04:35:49.533591+00
206	api	0087_dbgsheet_flag	2024-02-06 04:35:49.543235+00
207	api	0088_auto_20230303_0546	2024-02-06 04:35:49.558897+00
208	api	0089_auto_20231016_0153	2024-02-06 04:35:49.577073+00
209	api	0090_auto_20231115_0223	2024-02-06 04:35:49.590396+00
210	auth	0012_alter_user_first_name_max_length	2024-02-06 04:35:49.612092+00
211	combo	0001_initial	2024-02-06 04:35:49.697633+00
212	combo	0002_basic_elsa_product	2024-02-06 04:35:49.786531+00
213	combo	0003_auto_20220801_0341	2024-02-06 04:35:49.804519+00
214	combo	0004_combo_allow_discount	2024-02-06 04:35:49.814642+00
215	configuration	0004_adminip	2024-02-06 04:35:49.861903+00
216	configuration	0005_auto_20231222_0439	2024-02-06 04:35:49.964163+00
217	discount	0027_auto_20220419_0814	2024-02-06 04:35:50.088779+00
218	discount	0028_auto_20220702_0754	2024-02-06 04:35:50.126796+00
219	discount	0029_auto_20220726_1540	2024-02-06 04:35:50.223558+00
220	discount	0030_auto_20221123_0102	2024-02-06 04:35:50.459319+00
221	discount	0031_auto_20230913_0741	2024-02-06 04:35:50.531575+00
222	discount	0032_auto_20231016_0140	2024-02-06 04:35:50.659764+00
223	discount	0033_auto_20231114_0711	2024-02-06 04:35:50.682057+00
224	discount	0034_auto_20240108_0719	2024-02-06 04:35:50.709279+00
225	influencers	0019_auto_20220407_1103	2024-02-06 04:35:50.750945+00
226	influencers	0020_cost	2024-02-06 04:35:50.794078+00
227	influencers	0021_auto_20220418_0328	2024-02-06 04:35:50.845829+00
228	influencers	0022_cost_influencer_id	2024-02-06 04:35:50.88632+00
229	influencers	0023_auto_20220418_0415	2024-02-06 04:35:50.924465+00
230	influencers	0021_auto_20220414_0445	2024-02-06 04:35:50.958573+00
231	influencers	0024_merge_20220419_0902	2024-02-06 04:35:50.963148+00
232	influencers	0025_partnershipnew	2024-02-06 04:35:51.002733+00
233	influencers	0026_auto_20230824_0331	2024-02-06 04:35:51.019165+00
234	logs	0001_initial	2024-02-06 04:35:51.070539+00
235	payoo	0008_paypalvietnamorder	2024-02-06 04:35:51.123095+00
236	payoo	0009_my2p2cvietnamorder	2024-02-06 04:35:51.178356+00
237	payoo	0010_vietnamorder	2024-02-06 04:35:51.213327+00
238	payoo	0011_my2p2cindoorder	2024-02-06 04:35:51.250828+00
239	payoo	0012_paypaltaiwanorder	2024-02-06 04:35:51.295014+00
240	payoo	0013_paypalindoorder	2024-02-06 04:35:51.34322+00
241	speech_analyzer	0001_initial	2024-02-06 04:35:51.414516+00
242	zohoelsa	0020_auto_20220808_0837	2024-02-06 04:35:51.43322+00
243	zohoelsa	0021_leadsfakehistory_leadsglobalhistory_leadshistory	2024-02-06 04:35:51.652533+00
\.


--
-- Data for Name: django_session; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.django_session (session_key, session_data, expire_date) FROM stdin;
\.


--
-- Data for Name: growth_pageconfig; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.growth_pageconfig (id, url_id, active, info, effective, expire, created, updated) FROM stdin;
\.


--
-- Data for Name: influencers_cost; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.influencers_cost (year, month, cost, created, updated, id, influencer_id_id) FROM stdin;
\.


--
-- Data for Name: influencers_influencer; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.influencers_influencer (country, influencer_id, paypal_id, gsheet_id, default_discount_code, discount_code, influencer_name, created, updated, template, active, extra_info, discount_code_map, lead_source, promotion_map, template_map, promotion, effective, expire, inactive_redirect_link, comission, media_source_app, owner, start_date, banner_title, tracking_link) FROM stdin;
\.


--
-- Data for Name: influencers_membershipprice; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.influencers_membershipprice (id, country, one_month, three_month, six_months, one_year, lifetime, created, updated, data) FROM stdin;
\.


--
-- Data for Name: influencers_partnership; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.influencers_partnership (id, first_name, last_name, email, phone, company_name, job_title, city, country, detail_inquiry, created, updated, hubspot_resp) FROM stdin;
\.


--
-- Data for Name: influencers_partnershipnew; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.influencers_partnershipnew (id, first_name, last_name, email, contact, contact_type, company_name, country, social_media_link, website_link, publisher_already, how_you_promote, why_elsa, comments, hubspot_resp, created, updated) FROM stdin;
\.


--
-- Data for Name: logs_logevent; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.logs_logevent (id, data, created, updated, "user", ip, scope) FROM stdin;
\.


--
-- Data for Name: payoo_mojoorder; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payoo_mojoorder (order_no, session, data, created, updated) FROM stdin;
\.


--
-- Data for Name: payoo_momoorder; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payoo_momoorder (order_no, session, data, created, updated) FROM stdin;
\.


--
-- Data for Name: payoo_my2p2cindoorder; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payoo_my2p2cindoorder (order_no, session, data, created, updated) FROM stdin;
\.


--
-- Data for Name: payoo_my2p2cvietnamorder; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payoo_my2p2cvietnamorder (order_no, session, data, created, updated) FROM stdin;
\.


--
-- Data for Name: payoo_payooorder; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payoo_payooorder (order_no, session, created, data, updated) FROM stdin;
\.


--
-- Data for Name: payoo_payooorder2; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payoo_payooorder2 (order_no, session, data, created, updated) FROM stdin;
\.


--
-- Data for Name: payoo_paypalindoorder; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payoo_paypalindoorder (order_no, session, data, created, updated) FROM stdin;
\.


--
-- Data for Name: payoo_paypalorder; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payoo_paypalorder (order_no, session, data, created, updated) FROM stdin;
\.


--
-- Data for Name: payoo_paypaltaiwanorder; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payoo_paypaltaiwanorder (order_no, session, data, created, updated) FROM stdin;
\.


--
-- Data for Name: payoo_paypalvietnamorder; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payoo_paypalvietnamorder (order_no, session, data, created, updated) FROM stdin;
\.


--
-- Data for Name: payoo_shopeeorder; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payoo_shopeeorder (order_no, session, data, created, updated) FROM stdin;
\.


--
-- Data for Name: payoo_stripeonetimeorder; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payoo_stripeonetimeorder (order_no, session, data, created, updated) FROM stdin;
\.


--
-- Data for Name: payoo_stripesuborder; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payoo_stripesuborder (order_no, session, data, created, updated) FROM stdin;
\.


--
-- Data for Name: payoo_vietnamorder; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payoo_vietnamorder (order_no, session, data, created, updated) FROM stdin;
\.


--
-- Data for Name: payoo_xenditorder; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.payoo_xenditorder (order_no, session, data, created, updated) FROM stdin;
\.


--
-- Data for Name: social_auth_association; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.social_auth_association (id, server_url, handle, secret, issued, lifetime, assoc_type) FROM stdin;
\.


--
-- Data for Name: social_auth_code; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.social_auth_code (id, email, code, verified, "timestamp") FROM stdin;
\.


--
-- Data for Name: social_auth_nonce; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.social_auth_nonce (id, server_url, "timestamp", salt) FROM stdin;
\.


--
-- Data for Name: social_auth_partial; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.social_auth_partial (id, token, next_step, backend, data, "timestamp") FROM stdin;
\.


--
-- Data for Name: social_auth_usersocialauth; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.social_auth_usersocialauth (id, provider, uid, extra_data, user_id, created, modified) FROM stdin;
\.


--
-- Data for Name: speech_analyzer_pageconfig; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.speech_analyzer_pageconfig (id, url_id, active, info, codes, effective, expire, created, updated) FROM stdin;
\.


--
-- Data for Name: zohoelsa_leads; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.zohoelsa_leads (id, membership, name, email, phone, lead_source, address, "CRMID", utm_source, utm_campaign, facebook_adset, created, deal_id, utm_content, utm_term, discount_code, extra_col, data) FROM stdin;
\.


--
-- Data for Name: zohoelsa_leadsfake; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.zohoelsa_leadsfake (id, membership, name, email, phone, lead_source, address, crmid_fake, deal_id, utm_source, utm_campaign, utm_term, utm_content, facebook_adset, discount_code, created, extra_col, extra_crmid, flag, data) FROM stdin;
\.


--
-- Data for Name: zohoelsa_leadsfakehistory; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.zohoelsa_leadsfakehistory (id, membership, name, email, phone, lead_source, address, crmid_fake, deal_id, utm_source, utm_campaign, utm_term, utm_content, facebook_adset, discount_code, created, extra_col, extra_crmid, flag, data) FROM stdin;
\.


--
-- Data for Name: zohoelsa_leadsglobal; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.zohoelsa_leadsglobal (id, crm_id, membership, name, email, phone, lead_source, country, discount_code, search, data, gclid_field, voucher, paypal_tx, paypal_data, list_price, discount_price, discount_second_code, created, updated) FROM stdin;
\.


--
-- Data for Name: zohoelsa_leadsglobalhistory; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.zohoelsa_leadsglobalhistory (id, crm_id, membership, name, email, phone, lead_source, country, discount_code, search, data, gclid_field, voucher, paypal_tx, paypal_data, list_price, discount_price, discount_second_code, created, updated) FROM stdin;
\.


--
-- Data for Name: zohoelsa_leadshistory; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.zohoelsa_leadshistory (id, membership, name, email, phone, lead_source, address, "CRMID", deal_id, utm_source, utm_campaign, utm_term, utm_content, facebook_adset, discount_code, created, extra_col, data) FROM stdin;
\.


--
-- Data for Name: zohoelsa_token; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.zohoelsa_token (id, access_token, created, updated) FROM stdin;
\.


--
-- Name: api_accesstradecpqlmodel_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_accesstradecpqlmodel_id_seq', 1, false);


--
-- Name: api_accesstradecpqlmodelhistory_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_accesstradecpqlmodelhistory_id_seq', 1, false);


--
-- Name: api_affiliatetracking_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_affiliatetracking_id_seq', 1, false);


--
-- Name: api_assessmenttestaction_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_assessmenttestaction_id_seq', 1, false);


--
-- Name: api_assessmenttestuser_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_assessmenttestuser_id_seq', 1, false);


--
-- Name: api_campaignactiontype_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_campaignactiontype_id_seq', 1, false);


--
-- Name: api_campaignentryids_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_campaignentryids_id_seq', 1, false);


--
-- Name: api_campaignk12entryids_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_campaignk12entryids_id_seq', 1, false);


--
-- Name: api_campaignk12registration_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_campaignk12registration_id_seq', 1, false);


--
-- Name: api_campaignregistration_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_campaignregistration_id_seq', 1, false);


--
-- Name: api_chatbotlead_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_chatbotlead_id_seq', 1, false);


--
-- Name: api_couponcodefpt_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_couponcodefpt_id_seq', 1, false);


--
-- Name: api_dbgsheet_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_dbgsheet_id_seq', 1, false);


--
-- Name: api_externalvouchertracking_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_externalvouchertracking_id_seq', 1, false);


--
-- Name: api_freevoucheriplimit_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_freevoucheriplimit_id_seq', 1, false);


--
-- Name: api_freevoucherphonelimit_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_freevoucherphonelimit_id_seq', 1, false);


--
-- Name: api_fundiinorder_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_fundiinorder_id_seq', 1, false);


--
-- Name: api_gsheet_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_gsheet_id_seq', 1, false);


--
-- Name: api_htmlcachekeys_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_htmlcachekeys_id_seq', 1, false);


--
-- Name: api_hubspotform_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_hubspotform_id_seq', 1, false);


--
-- Name: api_hubspotjob_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_hubspotjob_id_seq', 1, false);


--
-- Name: api_lcdistrictmodel_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_lcdistrictmodel_id_seq', 1, false);


--
-- Name: api_lcprovincemodel_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_lcprovincemodel_id_seq', 1, false);


--
-- Name: api_lcwardmodel_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_lcwardmodel_id_seq', 1, false);


--
-- Name: api_mojopayment_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_mojopayment_id_seq', 1, false);


--
-- Name: api_ordervat_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_ordervat_id_seq', 1, false);


--
-- Name: api_paypalb2border_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_paypalb2border_id_seq', 1, false);


--
-- Name: api_paypalpayment_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_paypalpayment_id_seq', 1, false);


--
-- Name: api_paypalpending_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_paypalpending_id_seq', 1, false);


--
-- Name: api_paypalunverified_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_paypalunverified_id_seq', 1, false);


--
-- Name: api_quantityorder_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_quantityorder_id_seq', 1, false);


--
-- Name: api_raffle_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_raffle_id_seq', 1, false);


--
-- Name: api_referral_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_referral_id_seq', 1, false);


--
-- Name: api_referralpayment_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_referralpayment_id_seq', 1, false);


--
-- Name: api_subscription_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_subscription_id_seq', 1, false);


--
-- Name: api_successpayment_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_successpayment_id_seq', 1, false);


--
-- Name: api_testmodel_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_testmodel_id_seq', 1, false);


--
-- Name: api_trackingleadsource_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_trackingleadsource_id_seq', 1, false);


--
-- Name: api_vipwaitinglist_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_vipwaitinglist_id_seq', 1, false);


--
-- Name: api_voucher_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_voucher_id_seq', 1, false);


--
-- Name: api_xenditpayment_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_xenditpayment_id_seq', 1, false);


--
-- Name: api_yolaactivationcode_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.api_yolaactivationcode_id_seq', 1, false);


--
-- Name: auth_group_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.auth_group_id_seq', 1, false);


--
-- Name: auth_group_permissions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.auth_group_permissions_id_seq', 1, false);


--
-- Name: auth_permission_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.auth_permission_id_seq', 405, true);


--
-- Name: auth_user_groups_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.auth_user_groups_id_seq', 1, false);


--
-- Name: auth_user_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.auth_user_id_seq', 1, false);


--
-- Name: auth_user_user_permissions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.auth_user_user_permissions_id_seq', 1, false);


--
-- Name: combo_basicproduct_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.combo_basicproduct_id_seq', 19, true);


--
-- Name: combo_basicproducttype_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.combo_basicproducttype_id_seq', 1, false);


--
-- Name: combo_combo_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.combo_combo_id_seq', 1, false);


--
-- Name: configuration_adminip_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.configuration_adminip_id_seq', 1, false);


--
-- Name: configuration_configuration_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.configuration_configuration_id_seq', 1, true);


--
-- Name: configuration_revenuetrackingsheet_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.configuration_revenuetrackingsheet_id_seq', 3, true);


--
-- Name: dhl_token_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.dhl_token_id_seq', 1, false);


--
-- Name: discount_discountcoderestriction_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.discount_discountcoderestriction_id_seq', 1, false);


--
-- Name: discount_gotitdiscountcode_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.discount_gotitdiscountcode_id_seq', 1, false);


--
-- Name: discount_sodexotdiscountcode_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.discount_sodexotdiscountcode_id_seq', 1, false);


--
-- Name: django_admin_log_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.django_admin_log_id_seq', 1, false);


--
-- Name: django_content_type_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.django_content_type_id_seq', 126, true);


--
-- Name: django_migrations_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.django_migrations_id_seq', 243, true);


--
-- Name: growth_pageconfig_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.growth_pageconfig_id_seq', 1, false);


--
-- Name: influencers_cost_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.influencers_cost_id_seq', 1, false);


--
-- Name: influencers_membershipprice_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.influencers_membershipprice_id_seq', 1, false);


--
-- Name: influencers_partnership_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.influencers_partnership_id_seq', 1, false);


--
-- Name: influencers_partnershipnew_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.influencers_partnershipnew_id_seq', 1, false);


--
-- Name: logs_logevent_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.logs_logevent_id_seq', 1, false);


--
-- Name: social_auth_association_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.social_auth_association_id_seq', 1, false);


--
-- Name: social_auth_code_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.social_auth_code_id_seq', 1, false);


--
-- Name: social_auth_nonce_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.social_auth_nonce_id_seq', 1, false);


--
-- Name: social_auth_partial_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.social_auth_partial_id_seq', 1, false);


--
-- Name: social_auth_usersocialauth_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.social_auth_usersocialauth_id_seq', 1, false);


--
-- Name: speech_analyzer_pageconfig_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.speech_analyzer_pageconfig_id_seq', 1, false);


--
-- Name: zohoelsa_leads_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.zohoelsa_leads_id_seq', 1, false);


--
-- Name: zohoelsa_leadsfake_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.zohoelsa_leadsfake_id_seq', 1, false);


--
-- Name: zohoelsa_leadsfakehistory_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.zohoelsa_leadsfakehistory_id_seq', 1, false);


--
-- Name: zohoelsa_leadsglobal_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.zohoelsa_leadsglobal_id_seq', 1, false);


--
-- Name: zohoelsa_leadsglobalhistory_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.zohoelsa_leadsglobalhistory_id_seq', 1, false);


--
-- Name: zohoelsa_leadshistory_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.zohoelsa_leadshistory_id_seq', 1, false);


--
-- Name: zohoelsa_token_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.zohoelsa_token_id_seq', 1, false);


--
-- Name: api_accesstradecpqlmodel api_accesstradecpqlmodel_crm_lead_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_accesstradecpqlmodel
    ADD CONSTRAINT api_accesstradecpqlmodel_crm_lead_id_key UNIQUE (crm_lead_id);


--
-- Name: api_accesstradecpqlmodel api_accesstradecpqlmodel_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_accesstradecpqlmodel
    ADD CONSTRAINT api_accesstradecpqlmodel_pkey PRIMARY KEY (id);


--
-- Name: api_accesstradecpqlmodelhistory api_accesstradecpqlmodelhistory_crm_lead_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_accesstradecpqlmodelhistory
    ADD CONSTRAINT api_accesstradecpqlmodelhistory_crm_lead_id_key UNIQUE (crm_lead_id);


--
-- Name: api_accesstradecpqlmodelhistory api_accesstradecpqlmodelhistory_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_accesstradecpqlmodelhistory
    ADD CONSTRAINT api_accesstradecpqlmodelhistory_pkey PRIMARY KEY (id);


--
-- Name: api_affiliatetracking api_affiliatetracking_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_affiliatetracking
    ADD CONSTRAINT api_affiliatetracking_pkey PRIMARY KEY (id);


--
-- Name: api_assessmenttestaction api_assessmenttestaction_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_assessmenttestaction
    ADD CONSTRAINT api_assessmenttestaction_pkey PRIMARY KEY (id);


--
-- Name: api_assessmenttestuser api_assessmenttestuser_client_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_assessmenttestuser
    ADD CONSTRAINT api_assessmenttestuser_client_id_key UNIQUE (client_id);


--
-- Name: api_assessmenttestuser api_assessmenttestuser_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_assessmenttestuser
    ADD CONSTRAINT api_assessmenttestuser_pkey PRIMARY KEY (id);


--
-- Name: api_campaignactiontype api_campaignactiontype_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_campaignactiontype
    ADD CONSTRAINT api_campaignactiontype_pkey PRIMARY KEY (id);


--
-- Name: api_campaignentryids api_campaignentryids_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_campaignentryids
    ADD CONSTRAINT api_campaignentryids_pkey PRIMARY KEY (id);


--
-- Name: api_campaignk12entryids api_campaignk12entryids_entry_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_campaignk12entryids
    ADD CONSTRAINT api_campaignk12entryids_entry_id_key UNIQUE (entry_id);


--
-- Name: api_campaignk12entryids api_campaignk12entryids_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_campaignk12entryids
    ADD CONSTRAINT api_campaignk12entryids_pkey PRIMARY KEY (id);


--
-- Name: api_campaignk12registration api_campaignk12registration_invite_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_campaignk12registration
    ADD CONSTRAINT api_campaignk12registration_invite_id_key UNIQUE (invite_id);


--
-- Name: api_campaignk12registration api_campaignk12registration_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_campaignk12registration
    ADD CONSTRAINT api_campaignk12registration_pkey PRIMARY KEY (id);


--
-- Name: api_campaignregistration api_campaignregistration_invite_link_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_campaignregistration
    ADD CONSTRAINT api_campaignregistration_invite_link_key UNIQUE (invite_link);


--
-- Name: api_campaignregistration api_campaignregistration_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_campaignregistration
    ADD CONSTRAINT api_campaignregistration_pkey PRIMARY KEY (id);


--
-- Name: api_chatbotlead api_chatbotlead_messenger_user_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_chatbotlead
    ADD CONSTRAINT api_chatbotlead_messenger_user_id_key UNIQUE (messenger_user_id);


--
-- Name: api_chatbotlead api_chatbotlead_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_chatbotlead
    ADD CONSTRAINT api_chatbotlead_pkey PRIMARY KEY (id);


--
-- Name: api_codid api_codid_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_codid
    ADD CONSTRAINT api_codid_pkey PRIMARY KEY (id);


--
-- Name: api_couponcodefpt api_couponcodefpt_code_bafb8a0e_uniq; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_couponcodefpt
    ADD CONSTRAINT api_couponcodefpt_code_bafb8a0e_uniq UNIQUE (code);


--
-- Name: api_couponcodefpt api_couponcodefpt_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_couponcodefpt
    ADD CONSTRAINT api_couponcodefpt_pkey PRIMARY KEY (id);


--
-- Name: api_dbgsheet api_dbgsheet_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_dbgsheet
    ADD CONSTRAINT api_dbgsheet_pkey PRIMARY KEY (id);


--
-- Name: api_externalvouchertracking api_externalvouchertracking_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_externalvouchertracking
    ADD CONSTRAINT api_externalvouchertracking_pkey PRIMARY KEY (id);


--
-- Name: api_freevoucher api_freevoucher_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_freevoucher
    ADD CONSTRAINT api_freevoucher_pkey PRIMARY KEY (sms_code);


--
-- Name: api_freevoucherall api_freevoucherall_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_freevoucherall
    ADD CONSTRAINT api_freevoucherall_pkey PRIMARY KEY (sms_code);


--
-- Name: api_freevoucheriplimit api_freevoucheriplimit_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_freevoucheriplimit
    ADD CONSTRAINT api_freevoucheriplimit_pkey PRIMARY KEY (id);


--
-- Name: api_freevoucherphonelimit api_freevoucherphonelimit_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_freevoucherphonelimit
    ADD CONSTRAINT api_freevoucherphonelimit_pkey PRIMARY KEY (id);


--
-- Name: api_fundiinorder api_fundiinorder_order_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_fundiinorder
    ADD CONSTRAINT api_fundiinorder_order_id_key UNIQUE (order_id);


--
-- Name: api_fundiinorder api_fundiinorder_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_fundiinorder
    ADD CONSTRAINT api_fundiinorder_pkey PRIMARY KEY (id);


--
-- Name: api_gsheet api_gsheet_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_gsheet
    ADD CONSTRAINT api_gsheet_pkey PRIMARY KEY (id);


--
-- Name: api_htmlcachekeys api_htmlcachekeys_key_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_htmlcachekeys
    ADD CONSTRAINT api_htmlcachekeys_key_key UNIQUE (key);


--
-- Name: api_htmlcachekeys api_htmlcachekeys_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_htmlcachekeys
    ADD CONSTRAINT api_htmlcachekeys_pkey PRIMARY KEY (id);


--
-- Name: api_hubspotform api_hubspotform_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_hubspotform
    ADD CONSTRAINT api_hubspotform_pkey PRIMARY KEY (id);


--
-- Name: api_hubspotjob api_hubspotjob_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_hubspotjob
    ADD CONSTRAINT api_hubspotjob_pkey PRIMARY KEY (id);


--
-- Name: api_lcdistrictmodel api_lcdistrictmodel_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_lcdistrictmodel
    ADD CONSTRAINT api_lcdistrictmodel_pkey PRIMARY KEY (id);


--
-- Name: api_lcprovincemodel api_lcprovincemodel_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_lcprovincemodel
    ADD CONSTRAINT api_lcprovincemodel_pkey PRIMARY KEY (id);


--
-- Name: api_lcwardmodel api_lcwardmodel_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_lcwardmodel
    ADD CONSTRAINT api_lcwardmodel_pkey PRIMARY KEY (id);


--
-- Name: api_mojopayment api_mojopayment_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_mojopayment
    ADD CONSTRAINT api_mojopayment_pkey PRIMARY KEY (id);


--
-- Name: api_mojopayment api_mojopayment_transaction_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_mojopayment
    ADD CONSTRAINT api_mojopayment_transaction_id_key UNIQUE (transaction_id);


--
-- Name: api_ordervat api_ordervat_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_ordervat
    ADD CONSTRAINT api_ordervat_pkey PRIMARY KEY (id);


--
-- Name: api_paypalb2border api_paypalb2border_order_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_paypalb2border
    ADD CONSTRAINT api_paypalb2border_order_id_key UNIQUE (order_id);


--
-- Name: api_paypalb2border api_paypalb2border_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_paypalb2border
    ADD CONSTRAINT api_paypalb2border_pkey PRIMARY KEY (id);


--
-- Name: api_paypalb2border api_paypalb2border_transaction_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_paypalb2border
    ADD CONSTRAINT api_paypalb2border_transaction_id_key UNIQUE (transaction_id);


--
-- Name: api_paypalpayment api_paypalpayment_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_paypalpayment
    ADD CONSTRAINT api_paypalpayment_pkey PRIMARY KEY (id);


--
-- Name: api_paypalpayment api_paypalpayment_transaction_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_paypalpayment
    ADD CONSTRAINT api_paypalpayment_transaction_id_key UNIQUE (transaction_id);


--
-- Name: api_paypalpending api_paypalpending_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_paypalpending
    ADD CONSTRAINT api_paypalpending_pkey PRIMARY KEY (id);


--
-- Name: api_paypalpending api_paypalpending_tx_0a6c835b_uniq; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_paypalpending
    ADD CONSTRAINT api_paypalpending_tx_0a6c835b_uniq UNIQUE (tx);


--
-- Name: api_paypalunverified api_paypalunverified_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_paypalunverified
    ADD CONSTRAINT api_paypalunverified_pkey PRIMARY KEY (id);


--
-- Name: api_paypalunverified api_paypalunverified_tx_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_paypalunverified
    ADD CONSTRAINT api_paypalunverified_tx_key UNIQUE (tx);


--
-- Name: api_paypalunverified api_paypalunverified_url_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_paypalunverified
    ADD CONSTRAINT api_paypalunverified_url_key UNIQUE (url);


--
-- Name: api_quantityorder api_quantityorder_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_quantityorder
    ADD CONSTRAINT api_quantityorder_pkey PRIMARY KEY (id);


--
-- Name: api_raffle api_raffle_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_raffle
    ADD CONSTRAINT api_raffle_pkey PRIMARY KEY (id);


--
-- Name: api_referral api_referral_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_referral
    ADD CONSTRAINT api_referral_pkey PRIMARY KEY (id);


--
-- Name: api_referral api_referral_referral_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_referral
    ADD CONSTRAINT api_referral_referral_id_key UNIQUE (referral_id);


--
-- Name: api_referralpayment api_referralpayment_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_referralpayment
    ADD CONSTRAINT api_referralpayment_pkey PRIMARY KEY (id);


--
-- Name: api_subscription api_subscription_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_subscription
    ADD CONSTRAINT api_subscription_pkey PRIMARY KEY (id);


--
-- Name: api_successpayment api_successpayment_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_successpayment
    ADD CONSTRAINT api_successpayment_pkey PRIMARY KEY (id);


--
-- Name: api_testmodel api_testmodel_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_testmodel
    ADD CONSTRAINT api_testmodel_pkey PRIMARY KEY (id);


--
-- Name: api_trackingleadsource api_trackingleadsource_crm_id_27dc8cd7_uniq; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_trackingleadsource
    ADD CONSTRAINT api_trackingleadsource_crm_id_27dc8cd7_uniq UNIQUE (crm_id);


--
-- Name: api_trackingleadsource api_trackingleadsource_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_trackingleadsource
    ADD CONSTRAINT api_trackingleadsource_pkey PRIMARY KEY (id);


--
-- Name: api_vipwaitinglist api_vipwaitinglist_email_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_vipwaitinglist
    ADD CONSTRAINT api_vipwaitinglist_email_key UNIQUE (email);


--
-- Name: api_vipwaitinglist api_vipwaitinglist_invite_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_vipwaitinglist
    ADD CONSTRAINT api_vipwaitinglist_invite_id_key UNIQUE (invite_id);


--
-- Name: api_vipwaitinglist api_vipwaitinglist_invite_link_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_vipwaitinglist
    ADD CONSTRAINT api_vipwaitinglist_invite_link_key UNIQUE (invite_link);


--
-- Name: api_vipwaitinglist api_vipwaitinglist_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_vipwaitinglist
    ADD CONSTRAINT api_vipwaitinglist_pkey PRIMARY KEY (id);


--
-- Name: api_voucher api_voucher_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_voucher
    ADD CONSTRAINT api_voucher_pkey PRIMARY KEY (id);


--
-- Name: api_xenditpayment api_xenditpayment_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_xenditpayment
    ADD CONSTRAINT api_xenditpayment_pkey PRIMARY KEY (id);


--
-- Name: api_xenditpayment api_xenditpayment_transaction_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_xenditpayment
    ADD CONSTRAINT api_xenditpayment_transaction_id_key UNIQUE (transaction_id);


--
-- Name: api_yolaactivationcode api_yolaactivationcode_code_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_yolaactivationcode
    ADD CONSTRAINT api_yolaactivationcode_code_key UNIQUE (code);


--
-- Name: api_yolaactivationcode api_yolaactivationcode_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_yolaactivationcode
    ADD CONSTRAINT api_yolaactivationcode_pkey PRIMARY KEY (id);


--
-- Name: auth_group auth_group_name_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_group
    ADD CONSTRAINT auth_group_name_key UNIQUE (name);


--
-- Name: auth_group_permissions auth_group_permissions_group_id_permission_id_0cd325b0_uniq; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissions_group_id_permission_id_0cd325b0_uniq UNIQUE (group_id, permission_id);


--
-- Name: auth_group_permissions auth_group_permissions_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissions_pkey PRIMARY KEY (id);


--
-- Name: auth_group auth_group_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_group
    ADD CONSTRAINT auth_group_pkey PRIMARY KEY (id);


--
-- Name: auth_permission auth_permission_content_type_id_codename_01ab375a_uniq; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_permission
    ADD CONSTRAINT auth_permission_content_type_id_codename_01ab375a_uniq UNIQUE (content_type_id, codename);


--
-- Name: auth_permission auth_permission_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_permission
    ADD CONSTRAINT auth_permission_pkey PRIMARY KEY (id);


--
-- Name: auth_user_groups auth_user_groups_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_user_groups
    ADD CONSTRAINT auth_user_groups_pkey PRIMARY KEY (id);


--
-- Name: auth_user_groups auth_user_groups_user_id_group_id_94350c0c_uniq; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_user_groups
    ADD CONSTRAINT auth_user_groups_user_id_group_id_94350c0c_uniq UNIQUE (user_id, group_id);


--
-- Name: auth_user auth_user_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_user
    ADD CONSTRAINT auth_user_pkey PRIMARY KEY (id);


--
-- Name: auth_user_user_permissions auth_user_user_permissions_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_user_user_permissions
    ADD CONSTRAINT auth_user_user_permissions_pkey PRIMARY KEY (id);


--
-- Name: auth_user_user_permissions auth_user_user_permissions_user_id_permission_id_14a6b632_uniq; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_user_user_permissions
    ADD CONSTRAINT auth_user_user_permissions_user_id_permission_id_14a6b632_uniq UNIQUE (user_id, permission_id);


--
-- Name: auth_user auth_user_username_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_user
    ADD CONSTRAINT auth_user_username_key UNIQUE (username);


--
-- Name: combo_basicproduct combo_basicproduct_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.combo_basicproduct
    ADD CONSTRAINT combo_basicproduct_pkey PRIMARY KEY (id);


--
-- Name: combo_basicproduct combo_basicproduct_product_code_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.combo_basicproduct
    ADD CONSTRAINT combo_basicproduct_product_code_key UNIQUE (product_code);


--
-- Name: combo_basicproducttype combo_basicproducttype_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.combo_basicproducttype
    ADD CONSTRAINT combo_basicproducttype_pkey PRIMARY KEY (id);


--
-- Name: combo_combo combo_combo_combo_name_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.combo_combo
    ADD CONSTRAINT combo_combo_combo_name_key UNIQUE (combo_name);


--
-- Name: combo_combo combo_combo_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.combo_combo
    ADD CONSTRAINT combo_combo_pkey PRIMARY KEY (id);


--
-- Name: configuration_adminip configuration_adminip_ip_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.configuration_adminip
    ADD CONSTRAINT configuration_adminip_ip_key UNIQUE (ip);


--
-- Name: configuration_adminip configuration_adminip_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.configuration_adminip
    ADD CONSTRAINT configuration_adminip_pkey PRIMARY KEY (id);


--
-- Name: configuration_configuration configuration_configuration_name_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.configuration_configuration
    ADD CONSTRAINT configuration_configuration_name_key UNIQUE (name);


--
-- Name: configuration_configuration configuration_configuration_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.configuration_configuration
    ADD CONSTRAINT configuration_configuration_pkey PRIMARY KEY (id);


--
-- Name: configuration_revenuetrackingsheet configuration_revenuetrackingsheet_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.configuration_revenuetrackingsheet
    ADD CONSTRAINT configuration_revenuetrackingsheet_pkey PRIMARY KEY (id);


--
-- Name: configuration_revenuetrackingsheet configuration_revenuetrackingsheet_year_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.configuration_revenuetrackingsheet
    ADD CONSTRAINT configuration_revenuetrackingsheet_year_key UNIQUE (year);


--
-- Name: dhl_shipment dhl_shipment_dhl_id_97cd05d7_pk; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.dhl_shipment
    ADD CONSTRAINT dhl_shipment_dhl_id_97cd05d7_pk PRIMARY KEY (dhl_id);


--
-- Name: dhl_shipment dhl_shipment_fpt_sms_order_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.dhl_shipment
    ADD CONSTRAINT dhl_shipment_fpt_sms_order_id_key UNIQUE (fpt_sms_order_id);


--
-- Name: dhl_token dhl_token_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.dhl_token
    ADD CONSTRAINT dhl_token_pkey PRIMARY KEY (id);


--
-- Name: discount_discountcode discount_discountcode_code_a9a0042f_pk; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.discount_discountcode
    ADD CONSTRAINT discount_discountcode_code_a9a0042f_pk PRIMARY KEY (code);


--
-- Name: discount_discountcoderestriction discount_discountcoderestriction_code_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.discount_discountcoderestriction
    ADD CONSTRAINT discount_discountcoderestriction_code_key UNIQUE (code);


--
-- Name: discount_discountcoderestriction discount_discountcoderestriction_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.discount_discountcoderestriction
    ADD CONSTRAINT discount_discountcoderestriction_pkey PRIMARY KEY (id);


--
-- Name: discount_gotitdiscountcode discount_gotitdiscountcode_code_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.discount_gotitdiscountcode
    ADD CONSTRAINT discount_gotitdiscountcode_code_key UNIQUE (code);


--
-- Name: discount_gotitdiscountcode discount_gotitdiscountcode_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.discount_gotitdiscountcode
    ADD CONSTRAINT discount_gotitdiscountcode_pkey PRIMARY KEY (id);


--
-- Name: discount_sodexotdiscountcode discount_sodexotdiscountcode_code_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.discount_sodexotdiscountcode
    ADD CONSTRAINT discount_sodexotdiscountcode_code_key UNIQUE (code);


--
-- Name: discount_sodexotdiscountcode discount_sodexotdiscountcode_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.discount_sodexotdiscountcode
    ADD CONSTRAINT discount_sodexotdiscountcode_pkey PRIMARY KEY (id);


--
-- Name: discount_uniquediscountcode discount_uniquediscountcode_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.discount_uniquediscountcode
    ADD CONSTRAINT discount_uniquediscountcode_pkey PRIMARY KEY (unique_code);


--
-- Name: django_admin_log django_admin_log_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_admin_log
    ADD CONSTRAINT django_admin_log_pkey PRIMARY KEY (id);


--
-- Name: django_content_type django_content_type_app_label_model_76bd3d3b_uniq; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_content_type
    ADD CONSTRAINT django_content_type_app_label_model_76bd3d3b_uniq UNIQUE (app_label, model);


--
-- Name: django_content_type django_content_type_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_content_type
    ADD CONSTRAINT django_content_type_pkey PRIMARY KEY (id);


--
-- Name: django_migrations django_migrations_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_migrations
    ADD CONSTRAINT django_migrations_pkey PRIMARY KEY (id);


--
-- Name: django_session django_session_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_session
    ADD CONSTRAINT django_session_pkey PRIMARY KEY (session_key);


--
-- Name: growth_pageconfig growth_pageconfig_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.growth_pageconfig
    ADD CONSTRAINT growth_pageconfig_pkey PRIMARY KEY (id);


--
-- Name: growth_pageconfig growth_pageconfig_url_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.growth_pageconfig
    ADD CONSTRAINT growth_pageconfig_url_id_key UNIQUE (url_id);


--
-- Name: influencers_cost influencers_cost_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.influencers_cost
    ADD CONSTRAINT influencers_cost_pkey PRIMARY KEY (id);


--
-- Name: influencers_influencer influencers_influencer_influencer_id_407f8d46_pk; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.influencers_influencer
    ADD CONSTRAINT influencers_influencer_influencer_id_407f8d46_pk PRIMARY KEY (influencer_id);


--
-- Name: influencers_membershipprice influencers_membershipprice_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.influencers_membershipprice
    ADD CONSTRAINT influencers_membershipprice_pkey PRIMARY KEY (id);


--
-- Name: influencers_partnership influencers_partnership_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.influencers_partnership
    ADD CONSTRAINT influencers_partnership_pkey PRIMARY KEY (id);


--
-- Name: influencers_partnershipnew influencers_partnershipnew_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.influencers_partnershipnew
    ADD CONSTRAINT influencers_partnershipnew_pkey PRIMARY KEY (id);


--
-- Name: logs_logevent logs_logevent_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.logs_logevent
    ADD CONSTRAINT logs_logevent_pkey PRIMARY KEY (id);


--
-- Name: payoo_mojoorder payoo_mojoorder_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payoo_mojoorder
    ADD CONSTRAINT payoo_mojoorder_pkey PRIMARY KEY (order_no);


--
-- Name: payoo_momoorder payoo_momoorder_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payoo_momoorder
    ADD CONSTRAINT payoo_momoorder_pkey PRIMARY KEY (order_no);


--
-- Name: payoo_my2p2cindoorder payoo_my2p2cindoorder_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payoo_my2p2cindoorder
    ADD CONSTRAINT payoo_my2p2cindoorder_pkey PRIMARY KEY (order_no);


--
-- Name: payoo_my2p2cvietnamorder payoo_my2p2cvietnamorder_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payoo_my2p2cvietnamorder
    ADD CONSTRAINT payoo_my2p2cvietnamorder_pkey PRIMARY KEY (order_no);


--
-- Name: payoo_payooorder2 payoo_payooorder2_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payoo_payooorder2
    ADD CONSTRAINT payoo_payooorder2_pkey PRIMARY KEY (order_no);


--
-- Name: payoo_payooorder payoo_payooorder_order_no_3290d494_pk; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payoo_payooorder
    ADD CONSTRAINT payoo_payooorder_order_no_3290d494_pk PRIMARY KEY (order_no);


--
-- Name: payoo_paypalindoorder payoo_paypalindoorder_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payoo_paypalindoorder
    ADD CONSTRAINT payoo_paypalindoorder_pkey PRIMARY KEY (order_no);


--
-- Name: payoo_paypalorder payoo_paypalorder_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payoo_paypalorder
    ADD CONSTRAINT payoo_paypalorder_pkey PRIMARY KEY (order_no);


--
-- Name: payoo_paypaltaiwanorder payoo_paypaltaiwanorder_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payoo_paypaltaiwanorder
    ADD CONSTRAINT payoo_paypaltaiwanorder_pkey PRIMARY KEY (order_no);


--
-- Name: payoo_paypalvietnamorder payoo_paypalvietnamorder_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payoo_paypalvietnamorder
    ADD CONSTRAINT payoo_paypalvietnamorder_pkey PRIMARY KEY (order_no);


--
-- Name: payoo_shopeeorder payoo_shopeeorder_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payoo_shopeeorder
    ADD CONSTRAINT payoo_shopeeorder_pkey PRIMARY KEY (order_no);


--
-- Name: payoo_stripeonetimeorder payoo_stripeonetimeorder_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payoo_stripeonetimeorder
    ADD CONSTRAINT payoo_stripeonetimeorder_pkey PRIMARY KEY (order_no);


--
-- Name: payoo_stripesuborder payoo_stripesuborder_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payoo_stripesuborder
    ADD CONSTRAINT payoo_stripesuborder_pkey PRIMARY KEY (order_no);


--
-- Name: payoo_vietnamorder payoo_vietnamorder_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payoo_vietnamorder
    ADD CONSTRAINT payoo_vietnamorder_pkey PRIMARY KEY (order_no);


--
-- Name: payoo_xenditorder payoo_xenditorder_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.payoo_xenditorder
    ADD CONSTRAINT payoo_xenditorder_pkey PRIMARY KEY (order_no);


--
-- Name: social_auth_association social_auth_association_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_auth_association
    ADD CONSTRAINT social_auth_association_pkey PRIMARY KEY (id);


--
-- Name: social_auth_association social_auth_association_server_url_handle_078befa2_uniq; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_auth_association
    ADD CONSTRAINT social_auth_association_server_url_handle_078befa2_uniq UNIQUE (server_url, handle);


--
-- Name: social_auth_code social_auth_code_email_code_801b2d02_uniq; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_auth_code
    ADD CONSTRAINT social_auth_code_email_code_801b2d02_uniq UNIQUE (email, code);


--
-- Name: social_auth_code social_auth_code_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_auth_code
    ADD CONSTRAINT social_auth_code_pkey PRIMARY KEY (id);


--
-- Name: social_auth_nonce social_auth_nonce_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_auth_nonce
    ADD CONSTRAINT social_auth_nonce_pkey PRIMARY KEY (id);


--
-- Name: social_auth_nonce social_auth_nonce_server_url_timestamp_salt_f6284463_uniq; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_auth_nonce
    ADD CONSTRAINT social_auth_nonce_server_url_timestamp_salt_f6284463_uniq UNIQUE (server_url, "timestamp", salt);


--
-- Name: social_auth_partial social_auth_partial_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_auth_partial
    ADD CONSTRAINT social_auth_partial_pkey PRIMARY KEY (id);


--
-- Name: social_auth_usersocialauth social_auth_usersocialauth_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_auth_usersocialauth
    ADD CONSTRAINT social_auth_usersocialauth_pkey PRIMARY KEY (id);


--
-- Name: social_auth_usersocialauth social_auth_usersocialauth_provider_uid_e6b5e668_uniq; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_auth_usersocialauth
    ADD CONSTRAINT social_auth_usersocialauth_provider_uid_e6b5e668_uniq UNIQUE (provider, uid);


--
-- Name: speech_analyzer_pageconfig speech_analyzer_pageconfig_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.speech_analyzer_pageconfig
    ADD CONSTRAINT speech_analyzer_pageconfig_pkey PRIMARY KEY (id);


--
-- Name: speech_analyzer_pageconfig speech_analyzer_pageconfig_url_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.speech_analyzer_pageconfig
    ADD CONSTRAINT speech_analyzer_pageconfig_url_id_key UNIQUE (url_id);


--
-- Name: zohoelsa_leads zohoelsa_leads_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.zohoelsa_leads
    ADD CONSTRAINT zohoelsa_leads_pkey PRIMARY KEY (id);


--
-- Name: zohoelsa_leadsfake zohoelsa_leadsfake_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.zohoelsa_leadsfake
    ADD CONSTRAINT zohoelsa_leadsfake_pkey PRIMARY KEY (id);


--
-- Name: zohoelsa_leadsfakehistory zohoelsa_leadsfakehistory_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.zohoelsa_leadsfakehistory
    ADD CONSTRAINT zohoelsa_leadsfakehistory_pkey PRIMARY KEY (id);


--
-- Name: zohoelsa_leadsglobal zohoelsa_leadsglobal_crm_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.zohoelsa_leadsglobal
    ADD CONSTRAINT zohoelsa_leadsglobal_crm_id_key UNIQUE (crm_id);


--
-- Name: zohoelsa_leadsglobal zohoelsa_leadsglobal_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.zohoelsa_leadsglobal
    ADD CONSTRAINT zohoelsa_leadsglobal_pkey PRIMARY KEY (id);


--
-- Name: zohoelsa_leadsglobalhistory zohoelsa_leadsglobalhistory_crm_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.zohoelsa_leadsglobalhistory
    ADD CONSTRAINT zohoelsa_leadsglobalhistory_crm_id_key UNIQUE (crm_id);


--
-- Name: zohoelsa_leadsglobalhistory zohoelsa_leadsglobalhistory_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.zohoelsa_leadsglobalhistory
    ADD CONSTRAINT zohoelsa_leadsglobalhistory_pkey PRIMARY KEY (id);


--
-- Name: zohoelsa_leadshistory zohoelsa_leadshistory_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.zohoelsa_leadshistory
    ADD CONSTRAINT zohoelsa_leadshistory_pkey PRIMARY KEY (id);


--
-- Name: zohoelsa_token zohoelsa_token_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.zohoelsa_token
    ADD CONSTRAINT zohoelsa_token_pkey PRIMARY KEY (id);


--
-- Name: all_email_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX all_email_idx ON public.api_freevoucherall USING btree (email);


--
-- Name: all_phone_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX all_phone_idx ON public.api_freevoucherall USING btree (phone);


--
-- Name: api_accesstradecpqlmodel_crm_lead_id_1ca2e3a8_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_accesstradecpqlmodel_crm_lead_id_1ca2e3a8_like ON public.api_accesstradecpqlmodel USING btree (crm_lead_id varchar_pattern_ops);


--
-- Name: api_accesstradecpqlmodelhistory_crm_lead_id_7ea22a8c_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_accesstradecpqlmodelhistory_crm_lead_id_7ea22a8c_like ON public.api_accesstradecpqlmodelhistory USING btree (crm_lead_id varchar_pattern_ops);


--
-- Name: api_assessmenttestuser_client_id_a5fa18e9_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_assessmenttestuser_client_id_a5fa18e9_like ON public.api_assessmenttestuser USING btree (client_id varchar_pattern_ops);


--
-- Name: api_campaignactiontype_camp_email_reg_id_85b39584; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_campaignactiontype_camp_email_reg_id_85b39584 ON public.api_campaignactiontype USING btree (camp_email_reg_id);


--
-- Name: api_campaignentryids_camp_email_reg_id_d42263eb; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_campaignentryids_camp_email_reg_id_d42263eb ON public.api_campaignentryids USING btree (camp_email_reg_id);


--
-- Name: api_campaignk12entryids_camp_email_reg_id_a083063b; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_campaignk12entryids_camp_email_reg_id_a083063b ON public.api_campaignk12entryids USING btree (camp_email_reg_id);


--
-- Name: api_campaignk12entryids_entry_id_fb639355_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_campaignk12entryids_entry_id_fb639355_like ON public.api_campaignk12entryids USING btree (entry_id varchar_pattern_ops);


--
-- Name: api_campaignk12registration_invite_id_ed527e40_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_campaignk12registration_invite_id_ed527e40_like ON public.api_campaignk12registration USING btree (invite_id varchar_pattern_ops);


--
-- Name: api_campaignregistration_invite_link_550d84d2_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_campaignregistration_invite_link_550d84d2_like ON public.api_campaignregistration USING btree (invite_link varchar_pattern_ops);


--
-- Name: api_chatbotlead_messenger_user_id_993596f3_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_chatbotlead_messenger_user_id_993596f3_like ON public.api_chatbotlead USING btree (messenger_user_id varchar_pattern_ops);


--
-- Name: api_codid_id_8c9c771b_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_codid_id_8c9c771b_like ON public.api_codid USING btree (id varchar_pattern_ops);


--
-- Name: api_couponcodefpt_code_bafb8a0e_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_couponcodefpt_code_bafb8a0e_like ON public.api_couponcodefpt USING btree (code varchar_pattern_ops);


--
-- Name: api_freevoucher_sms_code_c79ab34f_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_freevoucher_sms_code_c79ab34f_like ON public.api_freevoucher USING btree (sms_code varchar_pattern_ops);


--
-- Name: api_freevoucherall_sms_code_1fb8af03_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_freevoucherall_sms_code_1fb8af03_like ON public.api_freevoucherall USING btree (sms_code varchar_pattern_ops);


--
-- Name: api_fundiinorder_order_id_77bdcf50_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_fundiinorder_order_id_77bdcf50_like ON public.api_fundiinorder USING btree (order_id varchar_pattern_ops);


--
-- Name: api_htmlcachekeys_key_f5ad208e_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_htmlcachekeys_key_f5ad208e_like ON public.api_htmlcachekeys USING btree (key varchar_pattern_ops);


--
-- Name: api_mojopayment_transaction_id_d0e6caf9_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_mojopayment_transaction_id_d0e6caf9_like ON public.api_mojopayment USING btree (transaction_id varchar_pattern_ops);


--
-- Name: api_paypalb2border_order_id_caf595e1_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_paypalb2border_order_id_caf595e1_like ON public.api_paypalb2border USING btree (order_id varchar_pattern_ops);


--
-- Name: api_paypalb2border_transaction_id_bbfa8b01_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_paypalb2border_transaction_id_bbfa8b01_like ON public.api_paypalb2border USING btree (transaction_id varchar_pattern_ops);


--
-- Name: api_paypalpayment_transaction_id_22c3ea82_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_paypalpayment_transaction_id_22c3ea82_like ON public.api_paypalpayment USING btree (transaction_id varchar_pattern_ops);


--
-- Name: api_paypalpending_tx_0a6c835b_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_paypalpending_tx_0a6c835b_like ON public.api_paypalpending USING btree (tx varchar_pattern_ops);


--
-- Name: api_paypalunverified_tx_083d1025_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_paypalunverified_tx_083d1025_like ON public.api_paypalunverified USING btree (tx varchar_pattern_ops);


--
-- Name: api_paypalunverified_url_8629ef1b_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_paypalunverified_url_8629ef1b_like ON public.api_paypalunverified USING btree (url varchar_pattern_ops);


--
-- Name: api_referral_referral_id_ae5e26e7_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_referral_referral_id_ae5e26e7_like ON public.api_referral USING btree (referral_id varchar_pattern_ops);


--
-- Name: api_trackingleadsource_crm_id_27dc8cd7_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_trackingleadsource_crm_id_27dc8cd7_like ON public.api_trackingleadsource USING btree (crm_id varchar_pattern_ops);


--
-- Name: api_vipwaitinglist_email_04ededdd_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_vipwaitinglist_email_04ededdd_like ON public.api_vipwaitinglist USING btree (email varchar_pattern_ops);


--
-- Name: api_vipwaitinglist_invite_id_918451f1_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_vipwaitinglist_invite_id_918451f1_like ON public.api_vipwaitinglist USING btree (invite_id varchar_pattern_ops);


--
-- Name: api_vipwaitinglist_invite_link_d1ee0689_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_vipwaitinglist_invite_link_d1ee0689_like ON public.api_vipwaitinglist USING btree (invite_link varchar_pattern_ops);


--
-- Name: api_xenditpayment_transaction_id_ef400331_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_xenditpayment_transaction_id_ef400331_like ON public.api_xenditpayment USING btree (transaction_id varchar_pattern_ops);


--
-- Name: api_yolaactivationcode_code_3930d8c7_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX api_yolaactivationcode_code_3930d8c7_like ON public.api_yolaactivationcode USING btree (code varchar_pattern_ops);


--
-- Name: auth_group_name_a6ea08ec_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX auth_group_name_a6ea08ec_like ON public.auth_group USING btree (name varchar_pattern_ops);


--
-- Name: auth_group_permissions_group_id_b120cbf9; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX auth_group_permissions_group_id_b120cbf9 ON public.auth_group_permissions USING btree (group_id);


--
-- Name: auth_group_permissions_permission_id_84c5c92e; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX auth_group_permissions_permission_id_84c5c92e ON public.auth_group_permissions USING btree (permission_id);


--
-- Name: auth_permission_content_type_id_2f476e4b; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX auth_permission_content_type_id_2f476e4b ON public.auth_permission USING btree (content_type_id);


--
-- Name: auth_user_groups_group_id_97559544; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX auth_user_groups_group_id_97559544 ON public.auth_user_groups USING btree (group_id);


--
-- Name: auth_user_groups_user_id_6a12ed8b; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX auth_user_groups_user_id_6a12ed8b ON public.auth_user_groups USING btree (user_id);


--
-- Name: auth_user_user_permissions_permission_id_1fbb5f2c; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX auth_user_user_permissions_permission_id_1fbb5f2c ON public.auth_user_user_permissions USING btree (permission_id);


--
-- Name: auth_user_user_permissions_user_id_a95ead1b; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX auth_user_user_permissions_user_id_a95ead1b ON public.auth_user_user_permissions USING btree (user_id);


--
-- Name: auth_user_username_6821ab7c_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX auth_user_username_6821ab7c_like ON public.auth_user USING btree (username varchar_pattern_ops);


--
-- Name: cache_path_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX cache_path_idx ON public.api_htmlcachekeys USING btree (path);


--
-- Name: camp_action_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX camp_action_idx ON public.api_campaignactiontype USING btree (camp_email_reg_id, action_name);


--
-- Name: camp_email_reg_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX camp_email_reg_idx ON public.api_campaignactiontype USING btree (camp_email_reg_id);


--
-- Name: campaign_registration_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX campaign_registration_idx ON public.api_campaignregistration USING btree (email, campaign_code);


--
-- Name: campaign_registrationk12_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX campaign_registrationk12_idx ON public.api_campaignk12registration USING btree (email, campaign_code);


--
-- Name: combo_basicproduct_product_code_fb822a7c_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX combo_basicproduct_product_code_fb822a7c_like ON public.combo_basicproduct USING btree (product_code varchar_pattern_ops);


--
-- Name: combo_combo_combo_name_f681a9f8_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX combo_combo_combo_name_f681a9f8_like ON public.combo_combo USING btree (combo_name varchar_pattern_ops);


--
-- Name: configuration_adminip_ip_04596025_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX configuration_adminip_ip_04596025_like ON public.configuration_adminip USING btree (ip varchar_pattern_ops);


--
-- Name: configuration_configuration_name_70407f79_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX configuration_configuration_name_70407f79_like ON public.configuration_configuration USING btree (name varchar_pattern_ops);


--
-- Name: couponcodefpt_flag; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX couponcodefpt_flag ON public.api_couponcodefpt USING btree (flag);


--
-- Name: dhl_shipment_dhl_id_97cd05d7_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX dhl_shipment_dhl_id_97cd05d7_like ON public.dhl_shipment USING btree (dhl_id varchar_pattern_ops);


--
-- Name: dhl_shipment_fpt_sms_order_id_34b99d03_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX dhl_shipment_fpt_sms_order_id_34b99d03_like ON public.dhl_shipment USING btree (fpt_sms_order_id varchar_pattern_ops);


--
-- Name: dhl_shipment_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX dhl_shipment_idx ON public.dhl_shipment USING btree (remitted, partner, delivery_status);


--
-- Name: dhl_shipment_remitted_3559a904; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX dhl_shipment_remitted_3559a904 ON public.dhl_shipment USING btree (remitted);


--
-- Name: discount_discountcode_code_a9a0042f_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX discount_discountcode_code_a9a0042f_like ON public.discount_discountcode USING btree (code varchar_pattern_ops);


--
-- Name: discount_discountcoderestriction_code_e175bdef_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX discount_discountcoderestriction_code_e175bdef_like ON public.discount_discountcoderestriction USING btree (code varchar_pattern_ops);


--
-- Name: discount_gotitdiscountcode_code_0d0f5e22_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX discount_gotitdiscountcode_code_0d0f5e22_like ON public.discount_gotitdiscountcode USING btree (code varchar_pattern_ops);


--
-- Name: discount_sodexotdiscountcode_code_6474ed10_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX discount_sodexotdiscountcode_code_6474ed10_like ON public.discount_sodexotdiscountcode USING btree (code varchar_pattern_ops);


--
-- Name: discount_uniquediscountcode_unique_code_aff504a9_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX discount_uniquediscountcode_unique_code_aff504a9_like ON public.discount_uniquediscountcode USING btree (unique_code varchar_pattern_ops);


--
-- Name: district_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX district_idx ON public.api_lcdistrictmodel USING btree (country_code, province_id);


--
-- Name: django_admin_log_content_type_id_c4bce8eb; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX django_admin_log_content_type_id_c4bce8eb ON public.django_admin_log USING btree (content_type_id);


--
-- Name: django_admin_log_user_id_c564eba6; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX django_admin_log_user_id_c564eba6 ON public.django_admin_log USING btree (user_id);


--
-- Name: django_session_expire_date_a5c62663; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX django_session_expire_date_a5c62663 ON public.django_session USING btree (expire_date);


--
-- Name: django_session_session_key_c0390e0f_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX django_session_session_key_c0390e0f_like ON public.django_session USING btree (session_key varchar_pattern_ops);


--
-- Name: email_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX email_idx ON public.api_freevoucher USING btree (email);


--
-- Name: gotit_discount_code_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX gotit_discount_code_idx ON public.discount_gotitdiscountcode USING btree (used, "using", last_modified);


--
-- Name: growth_pageconfig_url_id_9d69198e_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX growth_pageconfig_url_id_9d69198e_like ON public.growth_pageconfig USING btree (url_id varchar_pattern_ops);


--
-- Name: influencers_cost_influencer_id_id_a7d08f2e; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX influencers_cost_influencer_id_id_a7d08f2e ON public.influencers_cost USING btree (influencer_id_id);


--
-- Name: influencers_cost_influencer_id_id_a7d08f2e_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX influencers_cost_influencer_id_id_a7d08f2e_like ON public.influencers_cost USING btree (influencer_id_id varchar_pattern_ops);


--
-- Name: influencers_influencer_influencer_id_407f8d46_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX influencers_influencer_influencer_id_407f8d46_like ON public.influencers_influencer USING btree (influencer_id varchar_pattern_ops);


--
-- Name: invite_number_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX invite_number_idx ON public.api_vipwaitinglist USING btree (invite_number);


--
-- Name: ip_free_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ip_free_idx ON public.api_freevoucheriplimit USING btree (ip, discount_code, membership);


--
-- Name: lead_crmid_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX lead_crmid_idx ON public.zohoelsa_leads USING btree ("CRMID");


--
-- Name: lead_phone_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX lead_phone_idx ON public.zohoelsa_leads USING btree (phone);


--
-- Name: mojo_handled_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX mojo_handled_idx ON public.api_mojopayment USING btree (handled, created);


--
-- Name: ordervat_crm_id_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ordervat_crm_id_idx ON public.api_ordervat USING btree (crm_id, is_tracked);


--
-- Name: payoo_mojoorder_order_no_eb525509_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX payoo_mojoorder_order_no_eb525509_like ON public.payoo_mojoorder USING btree (order_no varchar_pattern_ops);


--
-- Name: payoo_momoorder_order_no_95aa78ef_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX payoo_momoorder_order_no_95aa78ef_like ON public.payoo_momoorder USING btree (order_no varchar_pattern_ops);


--
-- Name: payoo_my2p2cindoorder_order_no_cda9c780_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX payoo_my2p2cindoorder_order_no_cda9c780_like ON public.payoo_my2p2cindoorder USING btree (order_no varchar_pattern_ops);


--
-- Name: payoo_my2p2cvietnamorder_order_no_54f2dcaf_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX payoo_my2p2cvietnamorder_order_no_54f2dcaf_like ON public.payoo_my2p2cvietnamorder USING btree (order_no varchar_pattern_ops);


--
-- Name: payoo_payooorder2_order_no_e953fc87_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX payoo_payooorder2_order_no_e953fc87_like ON public.payoo_payooorder2 USING btree (order_no varchar_pattern_ops);


--
-- Name: payoo_payooorder_order_no_3290d494_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX payoo_payooorder_order_no_3290d494_like ON public.payoo_payooorder USING btree (order_no varchar_pattern_ops);


--
-- Name: payoo_paypalindoorder_order_no_110fbfa5_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX payoo_paypalindoorder_order_no_110fbfa5_like ON public.payoo_paypalindoorder USING btree (order_no varchar_pattern_ops);


--
-- Name: payoo_paypalorder_order_no_6097afea_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX payoo_paypalorder_order_no_6097afea_like ON public.payoo_paypalorder USING btree (order_no varchar_pattern_ops);


--
-- Name: payoo_paypaltaiwanorder_order_no_553c5b3f_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX payoo_paypaltaiwanorder_order_no_553c5b3f_like ON public.payoo_paypaltaiwanorder USING btree (order_no varchar_pattern_ops);


--
-- Name: payoo_paypalvietnamorder_order_no_c5d578f0_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX payoo_paypalvietnamorder_order_no_c5d578f0_like ON public.payoo_paypalvietnamorder USING btree (order_no varchar_pattern_ops);


--
-- Name: payoo_shopeeorder_order_no_cd0fd07d_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX payoo_shopeeorder_order_no_cd0fd07d_like ON public.payoo_shopeeorder USING btree (order_no varchar_pattern_ops);


--
-- Name: payoo_stripeonetimeorder_order_no_085f9028_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX payoo_stripeonetimeorder_order_no_085f9028_like ON public.payoo_stripeonetimeorder USING btree (order_no varchar_pattern_ops);


--
-- Name: payoo_stripesuborder_order_no_5a5f57a4_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX payoo_stripesuborder_order_no_5a5f57a4_like ON public.payoo_stripesuborder USING btree (order_no varchar_pattern_ops);


--
-- Name: payoo_vietnamorder_order_no_c44108b6_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX payoo_vietnamorder_order_no_c44108b6_like ON public.payoo_vietnamorder USING btree (order_no varchar_pattern_ops);


--
-- Name: payoo_xenditorder_order_no_0e049ba5_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX payoo_xenditorder_order_no_0e049ba5_like ON public.payoo_xenditorder USING btree (order_no varchar_pattern_ops);


--
-- Name: paypal_handled_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX paypal_handled_idx ON public.api_paypalpayment USING btree (handled, created);


--
-- Name: phone_free_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX phone_free_idx ON public.api_freevoucherphonelimit USING btree (phone, campaign, membership);


--
-- Name: phone_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX phone_idx ON public.api_freevoucher USING btree (phone);


--
-- Name: social_auth_code_code_a2393167; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX social_auth_code_code_a2393167 ON public.social_auth_code USING btree (code);


--
-- Name: social_auth_code_code_a2393167_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX social_auth_code_code_a2393167_like ON public.social_auth_code USING btree (code varchar_pattern_ops);


--
-- Name: social_auth_code_timestamp_176b341f; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX social_auth_code_timestamp_176b341f ON public.social_auth_code USING btree ("timestamp");


--
-- Name: social_auth_partial_timestamp_50f2119f; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX social_auth_partial_timestamp_50f2119f ON public.social_auth_partial USING btree ("timestamp");


--
-- Name: social_auth_partial_token_3017fea3; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX social_auth_partial_token_3017fea3 ON public.social_auth_partial USING btree (token);


--
-- Name: social_auth_partial_token_3017fea3_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX social_auth_partial_token_3017fea3_like ON public.social_auth_partial USING btree (token varchar_pattern_ops);


--
-- Name: social_auth_usersocialauth_uid_796e51dc; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX social_auth_usersocialauth_uid_796e51dc ON public.social_auth_usersocialauth USING btree (uid);


--
-- Name: social_auth_usersocialauth_uid_796e51dc_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX social_auth_usersocialauth_uid_796e51dc_like ON public.social_auth_usersocialauth USING btree (uid varchar_pattern_ops);


--
-- Name: social_auth_usersocialauth_user_id_17d28448; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX social_auth_usersocialauth_user_id_17d28448 ON public.social_auth_usersocialauth USING btree (user_id);


--
-- Name: sodexo_discount_code_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sodexo_discount_code_idx ON public.discount_sodexotdiscountcode USING btree (used, "using", last_modified);


--
-- Name: speech_analyzer_pageconfig_url_id_00691d70_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX speech_analyzer_pageconfig_url_id_00691d70_like ON public.speech_analyzer_pageconfig USING btree (url_id varchar_pattern_ops);


--
-- Name: subscription_crm_id_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX subscription_crm_id_idx ON public.api_subscription USING btree (crm_id, is_success, membership);


--
-- Name: subscription_order_id_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX subscription_order_id_idx ON public.api_subscription USING btree (order_id);


--
-- Name: success_payment_crm_id_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX success_payment_crm_id_idx ON public.api_successpayment USING btree (crm_id);


--
-- Name: udc_method_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX udc_method_idx ON public.discount_uniquediscountcode USING btree (method, used, "using", last_modified);


--
-- Name: unique_discount_code_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX unique_discount_code_idx ON public.discount_uniquediscountcode USING btree (used, "using", last_modified);


--
-- Name: voucher_search_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX voucher_search_idx ON public.api_voucher USING btree (prefix, membership, price, flag);


--
-- Name: voucher_voucher_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX voucher_voucher_idx ON public.api_voucher USING btree (voucher);


--
-- Name: ward_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ward_idx ON public.api_lcwardmodel USING btree (country_code, province_id, district_id);


--
-- Name: xendit_handled_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX xendit_handled_idx ON public.api_xenditpayment USING btree (handled, created);


--
-- Name: yolaactivationcode_flag; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX yolaactivationcode_flag ON public.api_yolaactivationcode USING btree (used);


--
-- Name: yolaactivationcode_type; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX yolaactivationcode_type ON public.api_yolaactivationcode USING btree (used, code_type);


--
-- Name: zohoelsa_leadsglobal_crm_id_5cd1513f_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX zohoelsa_leadsglobal_crm_id_5cd1513f_like ON public.zohoelsa_leadsglobal USING btree (crm_id varchar_pattern_ops);


--
-- Name: zohoelsa_leadsglobalhistory_crm_id_247e85dc_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX zohoelsa_leadsglobalhistory_crm_id_247e85dc_like ON public.zohoelsa_leadsglobalhistory USING btree (crm_id varchar_pattern_ops);


--
-- Name: api_campaignactiontype api_campaignactionty_camp_email_reg_id_85b39584_fk_api_campa; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_campaignactiontype
    ADD CONSTRAINT api_campaignactionty_camp_email_reg_id_85b39584_fk_api_campa FOREIGN KEY (camp_email_reg_id) REFERENCES public.api_campaignregistration(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: api_campaignentryids api_campaignentryids_camp_email_reg_id_d42263eb_fk_api_campa; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_campaignentryids
    ADD CONSTRAINT api_campaignentryids_camp_email_reg_id_d42263eb_fk_api_campa FOREIGN KEY (camp_email_reg_id) REFERENCES public.api_campaignregistration(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: api_campaignk12entryids api_campaignk12entry_camp_email_reg_id_a083063b_fk_api_campa; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.api_campaignk12entryids
    ADD CONSTRAINT api_campaignk12entry_camp_email_reg_id_a083063b_fk_api_campa FOREIGN KEY (camp_email_reg_id) REFERENCES public.api_campaignk12registration(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_group_permissions auth_group_permissio_permission_id_84c5c92e_fk_auth_perm; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissio_permission_id_84c5c92e_fk_auth_perm FOREIGN KEY (permission_id) REFERENCES public.auth_permission(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_group_permissions auth_group_permissions_group_id_b120cbf9_fk_auth_group_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissions_group_id_b120cbf9_fk_auth_group_id FOREIGN KEY (group_id) REFERENCES public.auth_group(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_permission auth_permission_content_type_id_2f476e4b_fk_django_co; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_permission
    ADD CONSTRAINT auth_permission_content_type_id_2f476e4b_fk_django_co FOREIGN KEY (content_type_id) REFERENCES public.django_content_type(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_user_groups auth_user_groups_group_id_97559544_fk_auth_group_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_user_groups
    ADD CONSTRAINT auth_user_groups_group_id_97559544_fk_auth_group_id FOREIGN KEY (group_id) REFERENCES public.auth_group(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_user_groups auth_user_groups_user_id_6a12ed8b_fk_auth_user_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_user_groups
    ADD CONSTRAINT auth_user_groups_user_id_6a12ed8b_fk_auth_user_id FOREIGN KEY (user_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_user_user_permissions auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_user_user_permissions
    ADD CONSTRAINT auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm FOREIGN KEY (permission_id) REFERENCES public.auth_permission(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_user_user_permissions auth_user_user_permissions_user_id_a95ead1b_fk_auth_user_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_user_user_permissions
    ADD CONSTRAINT auth_user_user_permissions_user_id_a95ead1b_fk_auth_user_id FOREIGN KEY (user_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: django_admin_log django_admin_log_content_type_id_c4bce8eb_fk_django_co; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_admin_log
    ADD CONSTRAINT django_admin_log_content_type_id_c4bce8eb_fk_django_co FOREIGN KEY (content_type_id) REFERENCES public.django_content_type(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: django_admin_log django_admin_log_user_id_c564eba6_fk_auth_user_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_admin_log
    ADD CONSTRAINT django_admin_log_user_id_c564eba6_fk_auth_user_id FOREIGN KEY (user_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: influencers_cost influencers_cost_influencer_id_id_a7d08f2e_fk_influence; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.influencers_cost
    ADD CONSTRAINT influencers_cost_influencer_id_id_a7d08f2e_fk_influence FOREIGN KEY (influencer_id_id) REFERENCES public.influencers_influencer(influencer_id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: social_auth_usersocialauth social_auth_usersocialauth_user_id_17d28448_fk_auth_user_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.social_auth_usersocialauth
    ADD CONSTRAINT social_auth_usersocialauth_user_id_17d28448_fk_auth_user_id FOREIGN KEY (user_id) REFERENCES public.auth_user(id) DEFERRABLE INITIALLY DEFERRED;


--
-- PostgreSQL database dump complete
--


{# NOAA writes names in capitals with stray spaces: "CHINA:  GANSU PROVINCE" becomes "China: Gansu Province" #}
{% macro tidy_name(column) -%}
replace(replace(replace(
  initcap(trim(regexp_replace({{ column }}, r'\s+', ' '), ' ,;')),
  ' Of ', ' of '), ' And ', ' and '), 'Turkey', 'Türkiye')
{%- endmacro %}

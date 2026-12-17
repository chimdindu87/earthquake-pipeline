{# Short forms such as SW stay in capitals, and the apostrophe keeps L'Aquila from becoming L'aquila #}
{# NOAA writes names in capitals with stray spaces: "CHINA:  GANSU PROVINCE" becomes "China: Gansu Province" #}
{% macro tidy_name(column) -%}
replace(replace(replace(
  {%- for short in ['USA', 'UK', 'SW', 'SE', 'NW', 'NE'] %}
  regexp_replace(
  {%- endfor %}
  regexp_replace(initcap(trim(regexp_replace({{ column }}, r'\s+', ' '), ' ,;'), " [](){}/|<>!?@^#$&~_,.:;*%+-'"), r"'S\b", "'s")
  {%- for short in ['USA', 'UK', 'SW', 'SE', 'NW', 'NE'] %}
  , r'\b{{ short | capitalize }}\b', '{{ short }}')
  {%- endfor %},
  ' Of ', ' of '), ' And ', ' and '), 'Turkey', 'Türkiye')
{%- endmacro %}

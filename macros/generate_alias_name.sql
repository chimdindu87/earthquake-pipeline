{# The fire drill builds its own copy of each table, with "drill_" in front of the name. Every other run adds nothing #}
{% macro generate_alias_name(custom_alias_name=none, node=none) -%}
{{ var('prefix', '') }}{{ custom_alias_name | trim if custom_alias_name else node.name }}
{%- endmacro %}

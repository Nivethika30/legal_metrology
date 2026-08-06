import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import AppShell from "../components/AppShell";
import RuleCard from "../components/RuleCard";
import RulesSidebar from "../components/RulesSidebar";
import api from "../services/api";
import "../styles/Rules.css";

export default function Rules() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialCategory = useRef(searchParams.get("category"));
  const [categories, setCategories] = useState([]); const [selectedCategory, setSelectedCategory] = useState(""); const [rules, setRules] = useState([]); const [query, setQuery] = useState("");
  const [categoriesLoading, setCategoriesLoading] = useState(true); const [rulesLoading, setRulesLoading] = useState(false); const [loadError, setLoadError] = useState(false);

  useEffect(() => { api.get("/categories").then(({ data }) => {
    setCategories(data);
    const initial = data.find(category => category.slug === initialCategory.current) || data[0];
    if (initial) setSelectedCategory(initial.slug);
  }).catch(() => setLoadError(true)).finally(() => setCategoriesLoading(false)); }, []);
  useEffect(() => { if (!selectedCategory) return; let active = true; Promise.resolve().then(() => { if (active) setRulesLoading(true); return api.get(`/categories/${selectedCategory}/rules`); }).then(({ data }) => { if (active) setRules(data); }).catch(() => { if (active) { setRules([]); setLoadError(true); } }).finally(() => { if (active) setRulesLoading(false); }); return () => { active = false; }; }, [selectedCategory]);

  const category = categories.find(item => item.slug === selectedCategory);
  const filteredRules = rules.filter(rule => `${rule.ruleNumber} ${rule.title} ${rule.description} ${rule.section}`.toLowerCase().includes(query.toLowerCase()));
  const selectCategory = item => { setSelectedCategory(item.slug); setSearchParams({ category: item.slug }); };
  return <AppShell><div className="rules-page"><span className="eyebrow">Legal Metrology library</span><h1>Rules Explorer</h1><p>Explore declaration requirements by the product category they apply to.</p><div className="rules-explorer"><RulesSidebar categories={categories} selectedCategory={selectedCategory} onSelect={selectCategory} loading={categoriesLoading} /><section className="rules-content"><div className="rules-toolbar"><label className="rules-search"><span aria-hidden="true">⌕</span><input value={query} onChange={e => setQuery(e.target.value)} disabled={!selectedCategory} placeholder="Search within this category" /></label></div><div className="rules-content-heading"><div><span className="eyebrow">Applicable rules</span><h2>{category?.name || "Select a category"}</h2></div>{category && <span className="rule-total">{category.ruleCount} rules</span>}</div>{loadError && !categories.length ? <div className="rules-empty"><h3>Rules are unavailable</h3><p>Could not load the rule library. Please try again shortly.</p></div> : rulesLoading ? <RuleSkeletons /> : <div className="rules-list">{filteredRules.length ? filteredRules.map(rule => <RuleCard key={`${rule.ruleNumber}-${rule.title}`} rule={rule} />) : <div className="rules-empty"><h3>{query ? "No matching rules" : "No rules in this category"}</h3><p>{query ? "Try a different keyword within the selected category." : "There are no applicable rules to display yet."}</p></div>}</div>}</section></div></div></AppShell>;
}

function RuleSkeletons() { return <div className="rules-list" aria-label="Loading rules">{[1, 2, 3].map(item => <div key={item} className="rule-card-skeleton"><span /><span /><span /></div>)}</div>; }

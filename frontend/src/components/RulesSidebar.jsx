const categoryIcons = { sparkles: "✦", utensils: "⌑", home: "⌂", cpu: "▣", heart: "♡", shirt: "◇", toy: "★", plug: "ϟ", baby: "◌", package: "□", cart: "▤", pen: "✎", more: "•••" };

/** @param {{ categories: Array<{id: number, name: string, icon: string, slug: string, ruleCount: number}>, selectedCategory: string, onSelect: (category: object) => void, loading: boolean }} props */
export default function RulesSidebar({ categories, selectedCategory, onSelect, loading }) {
  return <aside className="rules-categories" aria-label="Product categories">
    <div className="rules-categories-heading"><span>Product categories</span><small>Choose a category</small></div>
    {loading ? <div className="category-skeletons" aria-label="Loading categories">{[1, 2, 3, 4, 5, 6].map(item => <span key={item} className="skeleton-line" />)}</div> : categories.map(category => <button key={category.id} className={category.slug === selectedCategory ? "selected" : ""} onClick={() => onSelect(category)} aria-pressed={category.slug === selectedCategory}><span className="category-icon" aria-hidden="true">{categoryIcons[category.icon] || categoryIcons.more}</span><span className="category-name">{category.name}</span><span className="category-count">{category.ruleCount}</span></button>)}
  </aside>;
}

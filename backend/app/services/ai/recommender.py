from collections import defaultdict
from typing import Dict, List, Optional, Set, Tuple

from sqlalchemy.orm import Session

from app.models.d1_users import User
from app.models.d2_ai import RecommendationLog, UserInteraction
from app.models.d3_catalog import Category, Product
from app.models.d4_orders import Order, OrderItem


def _item_tokens(product: Product) -> Set[str]:
    tokens = {str(t).lower() for t in (product.tags_json or [])}
    tokens.add(product.brand.lower())
    tokens.add(f"cat:{product.category_id}")
    return tokens


def _jaccard(a: Set[str], b: Set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _popular_fallback_items(
    db: Session,
    *,
    limit: int,
    reason_text: str,
    exclude_ids: Optional[Set[int]] = None,
) -> List[Tuple[Product, float, str, str]]:
    excluded = exclude_ids or set()
    products = (
        db.query(Product)
        .filter(Product.is_active.is_(True), Product.stock_quantity > 0)
        .order_by(Product.avg_rating.desc(), Product.review_count.desc(), Product.id.asc())
        .all()
    )
    results: List[Tuple[Product, float, str, str]] = []
    for prod in products:
        if prod.id in excluded:
            continue
        score = round(min(0.99, 0.5 + (prod.avg_rating / 10.0) + min(prod.review_count, 10) * 0.02), 3)
        results.append((prod, score, "popular_fallback", reason_text))
        if len(results) >= limit:
            break
    return results


def generate_recommendations(
    db: Session,
    *,
    user: Optional[User],
    limit: int = 6,
    context: str = "home",
    simulate_ai_error: bool = False,
) -> Tuple[bool, bool, Optional[str], List[Tuple[Product, float, str, str]]]:
    """
    Generate personalized hybrid recommendations with explainable reasons,
    cold-start popularity fallback, and automatic exception fallback (SRS 3.2.4, 3.3.6).
    Returns: (personalized, fallback_used, fallback_reason, [(product, score, strategy, reason)])
    """
    if user is None:
        items = _popular_fallback_items(
            db,
            limit=limit,
            reason_text="Popular top-rated product for guest shoppers",
        )
        return False, False, None, items

    if not user.personalization_consent:
        items = _popular_fallback_items(
            db,
            limit=limit,
            reason_text="Trending top-rated item (AI personalization opted out)",
        )
        return False, False, None, items

    try:
        if simulate_ai_error:
            raise RuntimeError("Simulated AI scoring service failure")

        all_products = db.query(Product).filter(Product.is_active.is_(True), Product.stock_quantity > 0).all()
        if not all_products:
            return False, False, None, []

        categories_by_id = {c.id: c.name for c in db.query(Category).all()}
        prod_by_id = {p.id: p for p in all_products}

        # Gather user's historical interactions & purchases
        user_interactions = (
            db.query(UserInteraction)
            .filter(UserInteraction.user_id == user.id, UserInteraction.product_id.isnot(None))
            .order_by(UserInteraction.created_at.desc())
            .all()
        )
        purchased_ids = {
            row[0]
            for row in (
                db.query(OrderItem.product_id)
                .join(Order, OrderItem.order_id == Order.id)
                .filter(Order.user_id == user.id)
                .all()
            )
        }

        seed_weights: Dict[int, float] = defaultdict(float)
        for inter in user_interactions:
            if inter.product_id in prod_by_id or db.query(Product.id).filter(Product.id == inter.product_id).first():
                seed_weights[inter.product_id] += inter.weight
        for pid in purchased_ids:
            seed_weights[pid] = max(seed_weights[pid], 5.0)

        profile = user.profile
        pref_cats = {c.lower() for c in (profile.preferred_categories if profile else [])}

        # Cold-start check: no interactions and no preferred categories
        if not seed_weights and not pref_cats:
            items = _popular_fallback_items(
                db,
                limit=limit,
                reason_text="Popular top-rated item to help you get started",
            )
            return False, False, None, items

        # Collaborative signal: users who interacted with overlapping seed products
        collab_scores: Dict[int, float] = defaultdict(float)
        if seed_weights:
            peer_rows = (
                db.query(UserInteraction)
                .filter(
                    UserInteraction.user_id.isnot(None),
                    UserInteraction.user_id != user.id,
                    UserInteraction.product_id.in_(list(seed_weights.keys())),
                )
                .all()
            )
            peer_ids = {r.user_id for r in peer_rows}
            if peer_ids:
                peer_other = (
                    db.query(UserInteraction)
                    .filter(
                        UserInteraction.user_id.in_(list(peer_ids)),
                        UserInteraction.product_id.isnot(None),
                    )
                    .all()
                )
                for row in peer_other:
                    if row.product_id not in purchased_ids:
                        collab_scores[row.product_id] += row.weight * 0.15

        # Load any seed products (even if out of stock) for content similarity vectors
        seed_products = {}
        if seed_weights:
            for sp in db.query(Product).filter(Product.id.in_(list(seed_weights.keys()))).all():
                seed_products[sp.id] = sp

        scored_candidates: List[Tuple[Product, float, str, str]] = []
        for candidate in all_products:
            if candidate.id in purchased_ids:
                continue

            cand_tokens = _item_tokens(candidate)
            best_sim = 0.0
            best_seed_title: Optional[str] = None
            for sp_id, sp in seed_products.items():
                sim = _jaccard(cand_tokens, _item_tokens(sp))
                weighted_sim = sim * min(seed_weights[sp_id], 6.0) / 3.0
                if weighted_sim > best_sim:
                    best_sim = weighted_sim
                    best_seed_title = sp.title

            cat_name = categories_by_id.get(candidate.category_id, "Catalog")
            pref_boost = 0.35 if cat_name.lower() in pref_cats else 0.0
            budget_boost = 0.0
            if profile and profile.budget_max is not None and candidate.price <= profile.budget_max:
                if profile.budget_min is None or candidate.price >= profile.budget_min:
                    budget_boost = 0.15

            collab_val = min(collab_scores.get(candidate.id, 0.0), 0.8)
            quality_val = (candidate.avg_rating / 5.0) * 0.25
            total_score = round(best_sim + pref_boost + budget_boost + collab_val + quality_val, 3)

            if best_sim > 0.1 and collab_val > 0.1:
                strategy = "hybrid"
                reason = f"Similar to {best_seed_title} and popular with shoppers like you"
            elif best_sim > 0.1 and best_seed_title:
                strategy = "content_based"
                reason = f"Because you showed interest in {best_seed_title}"
            elif collab_val > 0.15:
                strategy = "collaborative"
                reason = f"Frequently explored by customers with similar {cat_name} tastes"
            elif pref_boost > 0:
                strategy = "content_based"
                reason = f"Matches your preferred {cat_name} category"
            else:
                strategy = "popular_fallback"
                reason = f"Top-rated in {cat_name} ({candidate.avg_rating:.1f}★)"

            scored_candidates.append((candidate, total_score, strategy, reason))

        scored_candidates.sort(key=lambda x: (-x[1], -x[0].avg_rating))
        selected = scored_candidates[:limit]

        # Log recommendations in D2
        for prod, sc, strat, rsn in selected:
            db.add(
                RecommendationLog(
                    user_id=user.id,
                    product_id=prod.id,
                    strategy=strat,
                    score=sc,
                    reason=rsn[:300],
                    context=context,
                )
            )
        db.commit()

        return True, False, None, selected
    except Exception as exc:
        db.rollback()
        items = _popular_fallback_items(
            db,
            limit=limit,
            reason_text="Popular top-rated item (automatic AI fallback)",
        )
        return False, True, f"AI scoring unavailable ({exc}); serving popular items", items


def find_budget_alternatives(
    db: Session,
    *,
    target: Product,
    max_budget: Optional[float] = None,
    limit: int = 4,
) -> List[Tuple[Product, float, str, str]]:
    """Suggest cheaper or budget-matched alternatives in the same category (SRS Survey Q9)."""
    budget_cap = max_budget if max_budget is not None else target.price
    candidates = (
        db.query(Product)
        .filter(
            Product.is_active.is_(True),
            Product.stock_quantity > 0,
            Product.id != target.id,
            Product.category_id == target.category_id,
            Product.price <= budget_cap,
        )
        .all()
    )
    target_tokens = _item_tokens(target)
    ranked: List[Tuple[Product, float, str, str]] = []
    for cand in candidates:
        sim = _jaccard(target_tokens, _item_tokens(cand))
        savings = round(target.price - cand.price, 2)
        score = round(0.5 + sim + (cand.avg_rating / 10.0), 3)
        if savings > 0:
            reason = f"Save ₹{savings:,.0f} compared to {target.title} ({cand.avg_rating:.1f}★)"
        else:
            reason = f"Comparable alternative within your ₹{budget_cap:,.0f} budget"
        ranked.append((cand, score, "budget_alternative", reason))

    ranked.sort(key=lambda x: (-x[1], x[0].price))
    return ranked[:limit]

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.auth import AuthenticatedUser, get_current_user
from app.database import get_db
from app.kinship import compute_generations, derive_kinship
from app.models import RelationshipEdge, Relative, TimelineEvent
from app.routers.helpers import (
    display_relationship_for,
    get_owned_relative,
    kinship_to_schema,
    load_kinship_graph,
)
from app.schemas import (
    FamilyTreeOut,
    KinshipResultOut,
    RelationshipEdgeCreateIn,
    RelationshipEdgeOut,
    TreeEdgeOut,
    TreeNodeOut,
)

router = APIRouter(prefix="/relationships", tags=["Relationships & Family Tree"])


@router.get("", response_model=list[RelationshipEdgeOut])
def list_relationships(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[RelationshipEdgeOut]:
    edges = db.query(RelationshipEdge).filter(RelationshipEdge.owner_id == user.user_id).all()
    return [RelationshipEdgeOut.model_validate(e) for e in edges]


@router.post("", response_model=RelationshipEdgeOut, status_code=status.HTTP_201_CREATED)
def create_relationship(
    body: RelationshipEdgeCreateIn,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> RelationshipEdgeOut:
    if body.from_relative_id == body.to_relative_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot link a person to themselves.")

    src = get_owned_relative(db, user.user_id, body.from_relative_id)
    dst = get_owned_relative(db, user.user_id, body.to_relative_id)

    # Check exact or symmetric duplicate for spouse/sibling.
    existing = (
        db.query(RelationshipEdge)
        .filter(
            RelationshipEdge.owner_id == user.user_id,
            RelationshipEdge.from_relative_id == body.from_relative_id,
            RelationshipEdge.to_relative_id == body.to_relative_id,
            RelationshipEdge.relation_type == body.relation_type,
        )
        .first()
    )
    if existing:
        return RelationshipEdgeOut.model_validate(existing)

    if body.relation_type == "parent":
        # Check for transitive cycles: if `from_relative_id` is already a descendant of
        # `to_relative_id`, adding `from_relative_id -> to_relative_id` creates a cycle.
        all_parent_edges = (
            db.query(RelationshipEdge.from_relative_id, RelationshipEdge.to_relative_id)
            .filter(
                RelationshipEdge.owner_id == user.user_id,
                RelationshipEdge.relation_type == "parent",
            )
            .all()
        )
        children_by_parent: dict[str, list[str]] = {}
        for p_id, c_id in all_parent_edges:
            children_by_parent.setdefault(p_id, []).append(c_id)

        stack = [body.to_relative_id]
        visited: set[str] = set()
        creates_cycle = False
        while stack:
            curr = stack.pop()
            if curr == body.from_relative_id:
                creates_cycle = True
                break
            if curr in visited:
                continue
            visited.add(curr)
            stack.extend(children_by_parent.get(curr, []))

        if creates_cycle:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cycle rejected: this parent link would create a circular ancestry loop.",
            )

    if body.relation_type in ("spouse", "sibling"):
        reverse = (
            db.query(RelationshipEdge)
            .filter(
                RelationshipEdge.owner_id == user.user_id,
                RelationshipEdge.from_relative_id == body.to_relative_id,
                RelationshipEdge.to_relative_id == body.from_relative_id,
                RelationshipEdge.relation_type == body.relation_type,
            )
            .first()
        )
        if reverse:
            return RelationshipEdgeOut.model_validate(reverse)

    edge = RelationshipEdge(
        owner_id=user.user_id,
        from_relative_id=src.id,
        to_relative_id=dst.id,
        relation_type=body.relation_type,
        label_override=body.label_override.strip() if body.label_override else None,
        notes=body.notes.strip() if body.notes else None,
    )
    db.add(edge)
    db.flush()

    summary = (
        f"Connected {src.full_name} as parent of {dst.full_name}."
        if body.relation_type == "parent"
        else f"Connected {src.full_name} and {dst.full_name} as {body.relation_type}s."
    )
    db.add(
        TimelineEvent(
            owner_id=user.user_id,
            relative_id=dst.id,
            event_type="relationship_updated",
            summary=summary,
            reference_id=edge.id,
        )
    )
    db.commit()
    db.refresh(edge)
    return RelationshipEdgeOut.model_validate(edge)


@router.delete("/{edge_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_relationship(
    edge_id: str,
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    edge = (
        db.query(RelationshipEdge)
        .filter(RelationshipEdge.id == edge_id, RelationshipEdge.owner_id == user.user_id)
        .first()
    )
    if edge is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Relationship not found.")
    db.delete(edge)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/kinship", response_model=KinshipResultOut)
def calculate_kinship(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    to_id: str = Query(..., description="Target relative ID"),
    from_id: str | None = Query(default=None, description="Source relative ID (defaults to Self)"),
) -> KinshipResultOut:
    people, edges, self_id = load_kinship_graph(db, user.user_id)
    src = from_id or self_id
    if not src:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No Self profile found.")
    return kinship_to_schema(derive_kinship(people, edges, src, to_id))


@router.get("/tree", response_model=FamilyTreeOut)
def get_family_tree(
    user: Annotated[AuthenticatedUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> FamilyTreeOut:
    rels = db.query(Relative).filter(Relative.owner_id == user.user_id).all()
    edge_rows = db.query(RelationshipEdge).filter(RelationshipEdge.owner_id == user.user_id).all()
    people, edge_inputs, self_id = load_kinship_graph(db, user.user_id)
    generations = compute_generations(people, edge_inputs, self_id)

    nodes: list[TreeNodeOut] = []
    for r in rels:
        k_out = kinship_to_schema(derive_kinship(people, edge_inputs, self_id, r.id)) if self_id else None
        nodes.append(
            TreeNodeOut(
                id=r.id,
                full_name=r.full_name,
                nickname=r.nickname,
                is_self=r.is_self,
                gender=r.gender,  # type: ignore[arg-type]
                preferred_language=r.preferred_language,
                city=r.city,
                display_relationship=display_relationship_for(r, k_out),
                indian_label=k_out.indian_label if k_out else None,
                confidence=k_out.confidence if k_out else "unknown",
                generation=generations.get(r.id, 0),
            )
        )

    label_map = {"parent": "parent of", "spouse": "spouse", "sibling": "sibling"}
    edges = [
        TreeEdgeOut(
            id=e.id,
            source=e.from_relative_id,
            target=e.to_relative_id,
            relation_type=e.relation_type,  # type: ignore[arg-type]
            label=e.label_override or label_map.get(e.relation_type, e.relation_type),
        )
        for e in edge_rows
    ]
    return FamilyTreeOut(self_relative_id=self_id, nodes=nodes, edges=edges)

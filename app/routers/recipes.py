from collections.abc import Sequence

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Recipe
from app.schemas import (
    RecipeCreate,
    RecipeListResponse,
    RecipeResponse,
)

router = APIRouter(
    prefix="/recipes",
    tags=["Recipes"],
)


@router.get(
    "/",
    response_model=list[RecipeListResponse],
    summary="Получить список рецептов",
)
async def get_recipes(
    db: AsyncSession = Depends(get_db),
) -> Sequence[Recipe]:
    query = select(Recipe).order_by(
        Recipe.views.desc(),
        Recipe.cooking_time.asc(),
    )

    result = await db.execute(query)

    return result.scalars().all()


@router.get(
    "/{recipe_id}",
    response_model=RecipeResponse,
    summary="Получить подробную информацию о рецепте",
)
async def get_recipe(
    recipe_id: int,
    db: AsyncSession = Depends(get_db),
) -> Recipe:
    result = await db.execute(select(Recipe).where(Recipe.id == recipe_id))

    recipe = result.scalar_one_or_none()

    if recipe is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Рецепт не найден",
        )

    recipe.views += 1

    await db.commit()
    await db.refresh(recipe)

    return recipe


@router.post(
    "/",
    response_model=RecipeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать новый рецепт",
)
async def create_recipe(
    recipe_data: RecipeCreate,
    db: AsyncSession = Depends(get_db),
) -> Recipe:
    new_recipe = Recipe(
        title=recipe_data.title,
        cooking_time=recipe_data.cooking_time,
        ingredients=recipe_data.ingredients,
        description=recipe_data.description,
    )

    db.add(new_recipe)

    await db.commit()
    await db.refresh(new_recipe)

    return new_recipe

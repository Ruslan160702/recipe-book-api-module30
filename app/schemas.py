from pydantic import BaseModel, ConfigDict, Field


class RecipeCreate(BaseModel):
    title: str = Field(
        min_length=2,
        max_length=255,
        description="Название рецепта",
    )

    cooking_time: int = Field(
        gt=0,
        description="Время приготовления в минутах",
    )

    ingredients: list[str] = Field(
        min_length=1,
        description="Список ингредиентов",
    )

    description: str = Field(
        min_length=5,
        description="Описание рецепта",
    )


class RecipeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    cooking_time: int
    ingredients: list[str]
    description: str
    views: int


class RecipeListResponse(BaseModel):
    id: int
    title: str
    views: int
    cooking_time: int

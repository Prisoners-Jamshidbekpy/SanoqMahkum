from pydantic import AnyHttpUrl, BaseModel, Field

UserId = str | int


class CompareRequest(BaseModel):
    user_id: UserId = Field(..., description="Backend user identifier.")
    front_image1: AnyHttpUrl
    front_image2: AnyHttpUrl
    front_image3: AnyHttpUrl
    back_image: AnyHttpUrl
    threshold: float | None = Field(
        default=None,
        ge=0,
        le=0.5,
        description=(
            "Cosine similarity threshold from 0 to 1. Default comes from FACE_MATCH_THRESHOLD."
        ),
    )
    min_matches: int | None = Field(
        default=None,
        ge=2,
        le=3,
        description="How many front images must match the back image. Default is 2.",
    )

    def front_image_urls(self) -> dict[str, str]:
        return {
            "front_image1": str(self.front_image1),
            "front_image2": str(self.front_image2),
            "front_image3": str(self.front_image3),
        }


class CompareResponse(BaseModel):
    user_id: UserId
    matched: bool

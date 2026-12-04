
"""
Operações relacionadas a produtos e ofertas Shopee.
"""

import json
from src.api import executar_query

def buscar_produtos(
    keyword: str | None = None,
    limit: int = 5,
    sort_type: int = 2,
    page: int = 1,
) -> dict:

    args = [
        f"page: {page}",
        f"limit: {limit}",
        f"sortType: {sort_type}",
    ]

    if keyword is not None:
        keyword_segura = json.dumps(
            keyword,
            ensure_ascii=False
        )
        args.append(f"keyword: {keyword_segura}")

    args_str = ", ".join(args)

    query = f"""
    {{
        productOfferV2({args_str}) {{
            nodes {{
                itemId
                commissionRate
                sellerCommissionRate
                shopeeCommissionRate
                commission
                sales
                priceMin
                priceMax
                productCatIds
                ratingStar
                priceDiscountRate
                imageUrl
                productName
                shopId
                shopName
                shopType
                productLink
                offerLink
                periodStartTime
                periodEndTime
            }}
            pageInfo {{
                page
                limit
                hasNextPage
            }}
        }}
    }}
    """

    data = executar_query(query)

    return data["productOfferV2"]

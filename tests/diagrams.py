"""Deterministic diagram fixtures for offline generation and WebKit previews."""
from writelab.demo import sample_set
from writelab.domain import PracticeSet


def diagram_set(kind):
    data = sample_set().model_dump()
    if kind == "process":
        question = "The diagram below shows how used glass bottles are recycled to make new bottles."
        stages = [
            ("Collection", "Used bottles left at collection points", "collect"),
            ("Transport", "Delivered to a recycling plant", "transport"),
            ("Sorting", "Separated by glass colour", "inspect"),
            ("Washing", "Labels and dirt removed with water", "wash"),
            ("Crushing", "Clean glass broken into small pieces", "grind"),
            ("Melting", "Heated in a furnace at 1,500°C", "heat"),
            ("Moulding", "Liquid glass shaped and cooled", "factory"),
            ("Reuse", "Bottles filled and sent to shops", "recycle"),
        ]
        chart = dict(kind=kind, title="Glass bottle recycling", cyclic=True,
                     stages=[dict(label=a, detail=b, icon=c) for a, b, c in stages])
        focus = "Tóm tắt vòng đời của chai thủy tinh từ thu gom đến tái sử dụng."
    elif kind == "map":
        question = "The maps below show the layout of the riverside district of Westford in 2000 and 2025."
        locations = ("north_west", "north", "north_east", "south_west", "south", "south_east")

        def plan(period, west, east, sites):
            return dict(period=period, west_junction=west, east_junction=east,
                        **{key: dict(name=name, symbol=symbol)
                           for key, (name, symbol) in zip(locations, sites)})

        chart = dict(kind=kind, title="Westford riverside district", main_road="High Street", southern_edge="river",
                     before=plan("2000", "north", "none", [
                         ("Woodland", "woods"), ("Primary school", "school"), ("Farmland", "farmland"),
                         ("Houses", "houses"), ("Factory", "factory"), ("Pond", "pond")]),
                     after=plan("2025", "both", "south", [
                         ("Public park", "park"), ("Primary school", "school"), ("Flats", "apartments"),
                         ("Houses", "houses"), ("Shops", "shops"), ("Car park", "parking")]))
        focus = "So sánh các khu vực hai bên đường High Street qua hai thời điểm."
    else:
        raise ValueError(kind)
    data["exam"].update(chart=chart, task1=question)
    data["task1_hints"]["focus"] = focus
    return PracticeSet.model_validate(data)

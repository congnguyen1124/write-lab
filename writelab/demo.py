"""A permanently separate, read-only example, never stored as a student's grade."""
from .domain import SAMPLE, Grade


def example():
    answers = [
        "Some people argue that cities should spend more on cycle lanes, while others prefer public transport. I will discuss both views in this essay.",
        "Building cycle lanes have many benefits. First, cycling can improve people's health. Second, safe lanes encourage people to leave their cars at home. In my town, a new path to the market has made cycling more popular. This is a good thing for the city.",
        "On the other hand, buses and trains can carry many passengers at once. For example, a bus can take dozens of people to work without adding dozens of cars to the road. Moreover, some residents live too far from work to cycle every day. However, public transport can also help older people who cannot ride a bicycle.",
        "In conclusion, both options are useful, but I think cities should give priority to public transport because it serves more people.",
    ]
    rewrite = [
        "Many cities have to decide whether to expand their cycle networks or improve bus and rail services. While safe cycle routes can make short trips healthier and cheaper, I believe public transport should take priority because it is accessible to a wider range of residents.",
        "One reason to invest in cycling is that people are more likely to leave their cars at home if they can ride safely. In my town, for instance, a protected path now connects a residential area to the local market. Before it opened, even experienced cyclists were reluctant to share the narrow main road with trucks. Many shoppers now cycle to the market, which has reduced the demand for parking there. Regular cycling also allows commuters to fit exercise into their daily routines without setting aside extra time.",
        "However, cycling is not a practical option for everyone. People who live far from their workplaces may find a daily ride exhausting, while some older residents are unable to cycle at all. A reliable bus service can meet the needs of both groups. If buses run frequently during rush hour, a single vehicle can carry dozens of workers who might otherwise drive separately. This makes better use of limited road space and can ease congestion on routes into the city centre.",
        "In conclusion, dedicated cycle lanes can improve health and reduce short car journeys. Nevertheless, I would give priority to public transport because it provides an alternative to driving for people of different ages and abilities, even over long distances.",
    ]
    scores = {
        "TA": (5, "Bài nêu hai quan điểm nhưng khá ngắn. Đến kết bài mới rõ bạn chọn phương án nào.",
               "Nêu lựa chọn ngay ở mở bài. Giải thích vì sao khả năng phục vụ nhiều nhóm dân cư quan trọng hơn lợi ích của xe đạp."),
        "CC": (6, "Hai đoạn thân bài có trọng tâm riêng. Một từ nối báo hiệu sự đối lập trong khi ý sau lại bổ sung cho ý trước.",
               "Đọc hai câu hai bên từ nối và xác định quan hệ giữa chúng trước khi chọn từ."),
        "LX": (6, "Từ vựng giao thông phù hợp. Một số cách diễn đạt chung chung làm giảm độ chính xác.",
               "Thay nhận xét chung bằng hệ quả cụ thể, chẳng hạn nhu cầu chỗ đỗ xe giảm."),
        "GR": (6, "Có cả câu đơn lẫn mệnh đề quan hệ. Cụm danh động từ làm chủ ngữ cần động từ số ít.",
               "Tìm chủ ngữ chính trước khi chia động từ. Trong câu này, chủ ngữ là hoạt động xây làn đường."),
    }
    corrections = [
        ("TA", "Introduction", "I will discuss both views in this essay.",
         "I believe public transport deserves priority because it serves a wider range of residents.",
         "Câu này chỉ báo trước bố cục. Nêu quan điểm và một lý do sẽ giúp người đọc theo dõi lập luận."),
        ("GR", "Body 1", "Building cycle lanes have", "Building cycle lanes has",
         "Chủ ngữ là cả cụm Building cycle lanes, diễn tả một hoạt động nên dùng has."),
        ("LX", "Body 1", "This is a good thing for the city.", "This can reduce demand for parking near the market.",
         "Cụm a good thing quá chung. Nêu một tác động cụ thể của việc đi xe đạp đến chợ."),
        ("CC", "Body 2", "However,", "In addition,",
         "Câu sau bổ sung thêm một nhóm người hưởng lợi, vì vậy từ nối chỉ sự đối lập không phù hợp."),
    ]
    result = Grade.model_validate({
        "scores": {c: dict(band=b, comment=m, advice=a) for c, (b, m, a) in scores.items()},
        "summary": "Hai quan điểm đã được tách rõ. Hãy phát triển thêm ví dụ, nêu lập trường sớm hơn và viết đủ 250 từ. Bản mẫu mở rộng các ý sẵn có.",
        "issues": [dict(label=label, criterion=c, section=s, original=o, occurrence=1,
                        replacement=r, explanation=e)
                   for label, (c, s, o, r, e) in zip(
                       ("Unclear position", "Subject–verb agreement", "Vague wording", "Linking word"), corrections)],
        "rewrite": rewrite,
        "expressions": [
            {"kind": "word", "phrase": "commuters",
             "meaning": "Người đi làm thường xuyên giữa nhà và nơi làm việc. Dùng khi mô tả nhu cầu đi lại hằng ngày.",
             "example": "Many commuters would cycle to work if the route were safer."},
            {"kind": "phrase", "phrase": "for instance",
             "meaning": "Chẳng hạn. Đặt sau một ý khái quát để giới thiệu ví dụ cụ thể.",
             "example": "In my town, for instance, a protected path connects a residential area to the market."},
            {"kind": "collocation", "phrase": "ease congestion",
             "meaning": "Giảm ùn tắc. Động từ ease diễn tả việc giảm bớt mức độ nghiêm trọng của một vấn đề.",
             "example": "More frequent buses could ease congestion in the city centre."},
            {"kind": "collocation", "phrase": "meet the needs of",
             "meaning": "Đáp ứng nhu cầu của một nhóm cụ thể. Đặt nhóm người sau giới từ of.",
             "example": "A reliable bus service can meet the needs of older residents."},
            {"kind": "collocation", "phrase": "give priority to",
             "meaning": "Ưu tiên một phương án. Sau to dùng danh từ hoặc động từ thêm -ing.",
             "example": "Cities should give priority to improving public transport."},
        ],
        "grammar": [
            {"topic": "Cụm danh động từ làm chủ ngữ", "pattern": "V-ing + object + singular verb",
             "explanation": "Trong Body 1, chủ ngữ là hoạt động xây làn xe đạp. Dù lanes ở số nhiều, cả cụm vẫn đi với has.",
             "example": "Building cycle lanes has many benefits."},
            {"topic": "Mệnh đề nhượng bộ", "pattern": "While + clause, main clause",
             "explanation": "Ở mở bài, dùng while để thừa nhận lợi ích của phương án thứ nhất, rồi nêu quan điểm chính ở mệnh đề sau.",
             "example": "While cycle paths benefit local residents, buses serve a wider range of passengers."},
            {"topic": "Điều kiện có thể xảy ra", "pattern": "If + present simple, subject + can + verb",
             "explanation": "Giải thích khi nào chính sách có thể tạo ra kết quả. Dùng can để tránh khẳng định hệ quả chắc chắn xảy ra.",
             "example": "If buses run more frequently, commuters can leave their cars at home."},
        ],
    }).report("2", answers)
    return {"exam": SAMPLE.model_dump(), "grades": {"2": [
        {"answers": answers, "result": result, "model": "Minh họa", "target": 7.0}
    ]}, "overall": None}


def sample_set():
    from .domain import PracticeSet
    return PracticeSet(exam=SAMPLE, task1_hints=sample_hints("1"), task2_hints=sample_hints("2"))


def sample_hints(task):
    """Offline help for the bundled cycling question, never for generated exams."""
    from .domain import Hints

    if task == "1":
        focus = "So sánh tỷ lệ người đi làm bằng xe đạp. Chú ý thứ hạng và ngoại lệ ở cuối kỳ."
        ideas = [
            ("Overview", "Cả ba thành phố đều kết thúc ở mức cao hơn năm 2000. Amsterdam luôn cao nhất, còn Berlin luôn thấp nhất."),
            ("Body 1 · Hai thành phố dẫn đầu", "Amsterdam và Copenhagen cùng tăng 24 điểm phần trăm, lần lượt từ 32% lên 56% và từ 22% lên 46%. So sánh mức giảm nhẹ của Amsterdam năm 2008 với đà tăng đều ở Copenhagen."),
            ("Body 2 · Diễn biến tại Berlin", "Tỷ lệ ở Berlin tăng từ 12% lên đỉnh 26% vào năm 2016 rồi giảm còn 24%. Trong bốn năm cuối, hai thành phố còn lại vẫn tăng."),
        ]
        paraphrases = [
            ("The line graph compares three European cities in terms of the proportion of commuters who cycled to work from 2000 to 2020.",
             "Đưa ba thành phố lên trước đại lượng cần so sánh và giữ nguyên khoảng thời gian."),
            ("The graph illustrates how the share of people commuting by bicycle changed in three European cities between 2000 and 2020.",
             "Dùng mệnh đề gián tiếp để nhấn vào sự thay đổi theo thời gian. Giữ nguyên địa điểm và hai mốc năm."),
        ]
    else:
        focus = "Đề yêu cầu thảo luận cả hai cách đầu tư và nêu rõ bạn ưu tiên cách nào."
        ideas = [
            ("Lập trường", "Có thể công nhận lợi ích sức khỏe của xe đạp nhưng ưu tiên giao thông công cộng vì phục vụ được nhiều nhóm cư dân hơn."),
            ("Body 1 · Làn đường an toàn", "Làn đường tách khỏi ô tô giúp người còn ngại đạp xe yên tâm đi các quãng ngắn. Lấy ví dụ một tuyến nối khu dân cư với chợ, từ đó giảm nhu cầu đỗ xe."),
            ("Body 2 · Khả năng tiếp cận", "Xe buýt phục vụ cả người lớn tuổi và người ở xa nơi làm việc. Một tuyến xe sáng sớm có thể giúp nhân viên bệnh viện đến kịp ca mà không cần ô tô."),
        ]
        paraphrases = [
            ("Some people favour greater investment in cycling facilities, while others argue that cities should improve public transport first.",
             "Trình bày hai quan điểm bằng hai mệnh đề song song và giữ nguyên vấn đề thứ tự ưu tiên."),
            ("Opinions differ on whether cities should spend more on infrastructure for cyclists or give priority to better public transport.",
             "Biến phần dẫn thành một câu hỏi lựa chọn gián tiếp. Sau câu dẫn, bạn vẫn cần nêu lập trường."),
        ]
    return Hints(
        focus=focus,
        ideas=[dict(label=label, detail=detail) for label, detail in ideas],
        paraphrases=[dict(sentence=sentence, note=note) for sentence, note in paraphrases],
    )

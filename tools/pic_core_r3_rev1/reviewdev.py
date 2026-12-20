from pic_models.rev1.verify import *

save(A / "dev-review.json", review(A / "dev", "dev"))
save(A / "interruption/review.json", review(A / "interruption", "recovery"))

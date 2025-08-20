from app.extensions import celery
from app.routes.plan import plan_service

@celery.task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_jitter=True,
    retry_kwargs={"max_retries": 3},
    name="app.tasks.gpt_task.generate_plan_task"
)
def generate_plan_task(self, user_id: str):
    resp, code = plan_service.generate_plan(user_id)
    return {"response": resp, "code": code}
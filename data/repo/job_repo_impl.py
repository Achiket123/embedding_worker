from data.datasource.job_datasource import JobDatasource
from domain.repo.job_repo import JobRepo

class JobRepoImpl(JobRepo):
    def __init__(self,job_datasource:JobDatasource):
        self.job_datasource = job_datasource

    def consume(self, channel_name:str):
        self.job_datasource.consume(channel_name)
        

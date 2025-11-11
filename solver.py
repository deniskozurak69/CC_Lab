from Pyro4 import expose
import random
import time


class Solver:
    def __init__(self, workers=None, input_file_name=None, output_file_name=None):
        self.input_file_name = input_file_name
        self.output_file_name = output_file_name
        self.workers = workers

    def solve(self):
        start_time = time.time()
        n = self.read_input()
        wk_cnt = len(self.workers)
        base_size = n // wk_cnt
        extra = n % wk_cnt
        chunk_sizes = [base_size + 1 if i < extra else base_size for i in range(wk_cnt)]

        worker_of_row = [0] * n
        cur_L = 0
        for i, size in enumerate(chunk_sizes):
            R = min(n, cur_L + size)
            for j in range(cur_L, R):
                worker_of_row[j] = i
            cur_L = R

        futures_init = []
        cur_L = 0
        for i, size in enumerate(chunk_sizes):
            R = min(n, cur_L + size)
            L = cur_L
            chunk_rows = self.adj_matrix[L:R]
            future = self.workers[i].send_chunk(str(L), str(R), chunk_rows)
            futures_init.append(future)
            cur_L = R
        for f in futures_init:
            f.value

        for k in range(n):
            worker_idx = worker_of_row[k]
            row_k_future = self.workers[worker_idx].get_row(str(k))
            row_k = row_k_future.value

            futures_update = []
            for i in range(wk_cnt):
                future = self.workers[i].mymap(str(k), str(n), row_k)
                futures_update.append(future)
            for f in futures_update:
                f.value

        new_matrix = [None] * n
        mapped = []
        cur_L = 0
        for i, size in enumerate(chunk_sizes):
            R = min(n, cur_L + size)
            future = self.workers[i].get_chunk()
            mapped.append((cur_L, future))
            cur_L = R
        new_matrix = self.myreduce(mapped, n)
        self.adj_matrix = new_matrix

        end_time = time.time()
        runtime = end_time - start_time
        self.write_output(runtime,str(n))

    @expose
    def send_chunk(self, L_str, R_str, chunk_rows):
        self.L = int(L_str)
        self.R = int(R_str)
        self.my_rows = chunk_rows

    @expose
    def get_row(self, k_str):
        k = int(k_str)
        return self.my_rows[k - self.L]

    @expose
    def mymap(self, k_str, n_str, row_k):
        k = int(k_str)
        n = int(n_str)
        for cur_row in self.my_rows:
            dist_ik = cur_row[k]
            for j in range(n):
                cur_row[j] = min(cur_row[j], dist_ik + row_k[j])

    @staticmethod
    def myreduce(mapped, n):
        new_matrix = [None] * n

        for L, f in mapped:
            print("reduce loop")
            chunk = f.value
            for idx, row in enumerate(chunk):
                new_matrix[L + idx] = row

        print("reduce done")
        return new_matrix

    @expose
    def get_chunk(self):
        return self.my_rows

    def read_input(self):
        f = open(self.input_file_name, 'r')
        n = int(f.readline())
        adj_matrix = []
        for _ in range(n):
            row = list(map(int, f.readline().strip().split()))
            adj_matrix.append(row)
        f.close()
        self.adj_matrix = adj_matrix
        return n

    def write_output(self, runtime, n_str):
        n = int(n_str)
        f = open(self.output_file_name, 'w')
        f.write("Runtime: {:.2f} seconds\n".format(runtime))
        sum=0
        for row in range(0,n):
            for col in range(row+1,n):
                sum+=self.adj_matrix[row][col]
                f.write('Distance between '+str(col)+' and '+str(row)+' is '+str(self.adj_matrix[row][col]) + "\n")
        f.write('\n'+"Result adjacency matrix: "+"\n")
        for row in self.adj_matrix:
            f.write(' '.join(map(str, row)) + '\n')
        f.write('\n'+str(sum))
        f.close()
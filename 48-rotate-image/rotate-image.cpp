class Solution {
public:
    void rotate(vector<vector<int>>& matrix) {
        int n = matrix.size(); // square matrix

        for (int r=0; r<n; r++)
        {
            for (int c=r; c<n-r-1; c++)
            {

                for (int i=1; i<4; i++)
                {
                    switch(i)
                    {
                        case 1:
                        {
                            swap(matrix[r][c],matrix[n-1-c][r]);
                            break;
                        }
                        case 2:
                        {
                            swap(matrix[n-1-c][r],matrix[n-1-r][n-1-c]);
                            break;
                        }
                        case 3:
                        {
                            swap(matrix[n-1-r][n-1-c],matrix[c][n-1-r]);
                            break;
                        }
                    }
                }
            }
        }        
    }
};
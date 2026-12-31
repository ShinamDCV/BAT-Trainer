class Solution {
public:
    void setZeroes(vector<vector<int>>& matrix) {

        int row_numb = matrix.size();
        int col_numb = matrix[0].size();
        vector<int> rowt(row_numb);
        vector<int> colt(col_numb);

        for (int r=0; r<row_numb; r++)
        {
            for (int c=0; c<col_numb; c++)
            {
                int el = matrix[r][c];
                if (el == 0)
                {
                    rowt[r] = 1;
                    colt[c] = 1;
                }
            }
        }

        for (int r=0; r<row_numb; r++)
        {
            for (int c=0; c<col_numb; c++)
            {
                if (rowt[r] == 1 || colt[c]==1) matrix[r][c] = 0; 
            }     
        }
        
    }
};